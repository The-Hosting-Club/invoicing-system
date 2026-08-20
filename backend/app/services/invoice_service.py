"""
Invoice Service.
Handles invoice CRUD, issuance, and cancellation.
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text
import json
import hashlib

from app.db.models import (
    Invoice, InvoiceLine, InvoiceStatus, Tenant, Customer,
    Reservation, PaymentAllocation, AuditLog, NumberSeries
)
from app.services.tax_calculator import TaxCalculator
from app.services.city_tax_calculator import CityTaxCalculator
from app.services.validator_11 import Validator11
from app.services.number_series import NumberSeriesService
from app.services.n8n_webhook import webhook, InvoiceEvents


class InvoiceService:
    """
    Invoice service.
    
    Handles:
    - CRUD operations
    - Issuance (atomically)
    - Cancellation (via credit note)
    - Idempotency
    """
    
    def __init__(self, db: Session, tenant: Tenant):
        self.db = db
        self.tenant = tenant
        self.tax_calc = TaxCalculator(db, tenant)
        self.city_tax_calc = CityTaxCalculator(db, tenant)
        self.validator = Validator11()
        self.number_service = NumberSeriesService(db, tenant)
    
    def create_invoice(
        self,
        customer_id: Optional[int] = None,
        reservation_id: Optional[int] = None,
        series_key: str = "GAST",
        lines: Optional[List[Dict[str, Any]]] = None,
        notes: Optional[str] = None,
        internal_notes: Optional[str] = None
    ) -> Invoice:
        """
        Create a new invoice (draft).
        
        Args:
            customer_id: Customer ID
            reservation_id: Reservation ID
            series_key: Number series key
            lines: Invoice lines
            notes: Notes for customer
            internal_notes: Internal notes
        
        Returns:
            Created Invoice
        """
        invoice = Invoice(
            tenant_id=self.tenant.id,
            customer_id=customer_id,
            reservation_id=reservation_id,
            series_key=series_key,
            status=InvoiceStatus.DRAFT,
            invoice_date=date.today(),
            currency="EUR",
            notes=notes,
            internal_notes=internal_notes
        )
        
        self.db.add(invoice)
        self.db.flush()
        
        # Add lines if provided
        if lines:
            for i, line_data in enumerate(lines):
                self._add_invoice_line(invoice, line_data, i)
        
        # Calculate totals
        self._calculate_totals(invoice)
        
        # Audit log
        self._add_audit_log(invoice, "create", None, invoice.__dict__)
        
        self.db.flush()
        
        # Send webhook
        webhook.send_event_sync(InvoiceEvents.CREATED, {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "total": str(invoice.total),
            "status": invoice.status.value
        })
        
        return invoice
    
    def _add_invoice_line(self, invoice: Invoice, line_data: Dict[str, Any], sort_order: int):
        """Add line to invoice."""
        tax_code = line_data.get("tax_code", "AT_10")
        
        # Calculate net amount from unit_price * quantity if not provided
        quantity = Decimal(str(line_data.get("quantity", 1)))
        unit_price = Decimal(str(line_data.get("unit_price", 0)))
        discount_percent = Decimal(str(line_data.get("discount_percent", 0)))
        discount_amount = Decimal(str(line_data.get("discount_amount", 0)))
        
        if "net_amount" in line_data:
            net_amount = Decimal(str(line_data["net_amount"]))
        else:
            # Calculate: (quantity * unit_price) - discount
            gross = quantity * unit_price
            if discount_percent > 0:
                discount = gross * discount_percent / 100
            else:
                discount = discount_amount
            net_amount = gross - discount
        
        # Calculate tax
        tax_result = self.tax_calc.calculate(net_amount, tax_code)
        
        line = InvoiceLine(
            description=line_data.get("description", ""),
            quantity=Decimal(str(line_data.get("quantity", 1))),
            unit_type=line_data.get("unit", "piece"),
            unit_price=Decimal(str(line_data.get("unit_price", 0))),
            discount_percent=Decimal(str(line_data.get("discount_percent", 0))),
            discount_amount=Decimal(str(line_data.get("discount_amount", 0))),
            net_amount=net_amount,
            tax_rate_value=tax_result.tax_rate,
            tax_amount=tax_result.tax_amount,
            gross_amount=tax_result.gross_amount,
            city_tax_relevant=line_data.get("city_tax_relevant", False),
            service_period_from=line_data.get("service_period_from"),
            service_period_to=line_data.get("service_period_to"),
            property_id=line_data.get("property_id"),
            unit_id=line_data.get("unit_id"),
            cost_center_id=line_data.get("cost_center_id"),
            revenue_account=line_data.get("revenue_account"),
            sort_order=sort_order
        )
        invoice.lines.append(line)
    
    def _calculate_totals(self, invoice: Invoice):
        """Calculate invoice totals."""
        subtotal = Decimal("0")
        tax_amount = Decimal("0")
        city_tax_amount = Decimal("0")
        
        for line in invoice.lines:
            subtotal += line.net_amount
            tax_amount += line.tax_amount
            if line.city_tax_relevant:
                city_tax_amount += line.net_amount
        
        invoice.subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        invoice.tax_amount = tax_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        invoice.total = (subtotal + tax_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        invoice.city_tax_amount = city_tax_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        
        # Check if Kleinbetragsrechnung
        invoice.is_kleinbetragsrechnung = self.validator.is_kleinbetragsrechnung(invoice.total)
        
        # Set UID fields
        if invoice.is_kleinbetragsrechnung:
            invoice.issuer_uid = None  # Not required
            invoice.recipient_uid = None
        else:
            invoice.issuer_uid = self.tenant.uid_number
            # recipient_uid set during validation
    
    def validate_invoice(self, invoice_id: int, force_full_invoice: bool = False) -> Dict[str, Any]:
        """
        Validate invoice against §11 requirements.
        
        Returns:
            Validation result with is_valid, errors, warnings
        """
        invoice = self.db.query(Invoice).get(invoice_id)
        
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")
        
        # Get customer
        customer = None
        if invoice.customer_id:
            customer = self.db.query(Customer).get(invoice.customer_id)
        
        # Validate
        result = self.validator.validate(
            gross_amount=invoice.total,
            net_amount=invoice.subtotal,
            tax_amount=invoice.tax_amount,
            tax_rate=invoice.lines[0].tax_rate_value if invoice.lines else None,
            issuer_name_address=self._get_issuer_address(),
            recipient_name_address=self._get_recipient_address(customer),
            service_description=self._get_service_description(invoice),
            service_date=invoice.service_period_to or invoice.invoice_date,
            invoice_date=invoice.invoice_date,
            invoice_number=invoice.invoice_number,
            issuer_uid=self.tenant.uid_number,
            recipient_uid=customer.uid_number if customer else None,
            regime=invoice.regime,
            force_full_invoice=force_full_invoice
        )
        
        return {
            "is_valid": result.is_valid,
            "errors": result.errors,
            "warnings": result.warnings,
            "invoice_type": result.invoice_type
        }
    
    def issue_invoice(self, invoice_id: int) -> Invoice:
        """
        Issue invoice (atomically).
        
        Steps:
        1. Validate
        2. Calculate totals
        3. Generate number
        4. Create snapshot
        5. Set status to issued
        6. Audit log
        
        Returns:
            Issued Invoice
        """
        # Start transaction
        invoice = self.db.query(Invoice).get(invoice_id)
        
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")
        
        if invoice.status != InvoiceStatus.DRAFT:
            raise ValueError(f"Invoice cannot be issued (status: {invoice.status})")
        
        # Calculate totals first
        self._calculate_totals(invoice)
        
        # Generate invoice number before validation
        invoice.invoice_number = self.number_service.get_next_number(
            invoice.series_key or "INV",
            invoice.invoice_date.year
        )
        
        # Validate (now with invoice number)
        validation = self.validate_invoice(invoice_id)
        if not validation["is_valid"]:
            raise ValueError(f"Invoice validation failed: {validation["errors"]}")
        
        # Create snapshot
        snapshot = self._create_snapshot(invoice)
        invoice.snapshot_json = json.dumps(snapshot)
        invoice.snapshot_hash = hashlib.sha256(
            invoice.snapshot_json.encode()
        ).hexdigest()
        
        # Set status
        invoice.status = InvoiceStatus.ISSUED
        invoice.issued_at = datetime.utcnow()
        
        # Set issuer UID
        invoice.issuer_uid = self.tenant.uid_number
        
        # Audit log
        self._add_audit_log(invoice, "issue", None, {
            "invoice_number": invoice.invoice_number,
            "total": str(invoice.total)
        })
        
        self.db.flush()
        
        # Send webhook
        webhook.send_event_sync(InvoiceEvents.CREATED, {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "total": str(invoice.total),
            "status": invoice.status.value
        })
        
        return invoice
    
    def cancel_invoice(self, invoice_id: int, reason: Optional[str] = None) -> Invoice:
        """
        Cancel invoice (via credit note).
        
        Creates a credit note for the full amount.
        
        Returns:
            Original invoice (now CANCELLED)
        """
        invoice = self.db.query(Invoice).get(invoice_id)
        
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")
        
        if invoice.status not in [InvoiceStatus.ISSUED, InvoiceStatus.PAID]:
            raise ValueError(f"Invoice cannot be cancelled (status: {invoice.status})")
        
        # Create credit note
        credit_note = Invoice(
            tenant_id=self.tenant.id,
            customer_id=invoice.customer_id,
            reservation_id=invoice.reservation_id,
            series_key="GUTSCHRIFT",
            status=InvoiceStatus.ISSUED,
            invoice_date=date.today(),
            due_date=invoice.due_date,
            subtotal=-invoice.subtotal,
            tax_amount=-invoice.tax_amount,
            total=-invoice.total,
            city_tax_amount=-invoice.city_tax_amount,
            currency=invoice.currency,
            regime=invoice.regime,
            issuer_uid=self.tenant.uid_number,
            recipient_uid=invoice.recipient_uid,
            notes=f"Gutschrift zu {invoice.invoice_number}\n{reason if reason else ""}",
            issued_at=datetime.utcnow()
        )
        
        self.db.add(credit_note)
        self.db.flush()
        
        # Generate credit note number
        credit_note.invoice_number = self.number_service.get_next_number(
            "GUTSCHRIFT",
            credit_note.invoice_date.year
        )
        
        # Create snapshot for credit note
        snapshot = self._create_snapshot(credit_note)
        credit_note.snapshot_json = json.dumps(snapshot)
        credit_note.snapshot_hash = hashlib.sha256(
            credit_note.snapshot_json.encode()
        ).hexdigest()
        
        # Mark original as cancelled
        invoice.status = InvoiceStatus.CANCELLED
        invoice.cancelled_at = datetime.utcnow()
        
        # Audit log
        self._add_audit_log(invoice, "cancel", {"status": "issued"}, {
            "status": "cancelled",
            "credit_note": credit_note.invoice_number
        })
        
        self.db.flush()
        
        # Send webhook
        webhook.send_event_sync(InvoiceEvents.CREATED, {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "total": str(invoice.total),
            "status": invoice.status.value
        })
        
        return invoice
    
    def _create_snapshot(self, invoice: Invoice) -> Dict[str, Any]:
        """Create immutable snapshot of invoice."""
        lines = self.db.query(InvoiceLine).filter(
            InvoiceLine.invoice_id == invoice.id
        ).all()
        
        return {
            "invoice_number": invoice.invoice_number,
            "invoice_date": str(invoice.invoice_date),
            "due_date": str(invoice.due_date) if invoice.due_date else None,
            "status": invoice.status.value,
            "subtotal": str(invoice.subtotal),
            "tax_amount": str(invoice.tax_amount),
            "total": str(invoice.total),
            "city_tax_amount": str(invoice.city_tax_amount),
            "currency": invoice.currency,
            "regime": invoice.regime,
            "issuer_uid": invoice.issuer_uid,
            "recipient_uid": invoice.recipient_uid,
            "is_kleinbetragsrechnung": invoice.is_kleinbetragsrechnung,
            "lines": [
                {
                    "description": line.description,
                    "quantity": str(line.quantity),
                    "unit": line.unit,
                    "unit_price": str(line.unit_price),
                    "net_amount": str(line.net_amount),
                    "tax_rate": str(line.tax_rate_value),
                    "tax_amount": str(line.tax_amount),
                    "gross_amount": str(line.gross_amount),
                    "city_tax_relevant": line.city_tax_relevant,
                }
                for line in lines
            ],
            "snapshot_timestamp": datetime.utcnow().isoformat(),
            "snapshot_version": "1.0"
        }
    
    def _get_issuer_address(self) -> str:
        """Get issuer address string."""
        # TODO: Get from company profile
        return f"{self.tenant.name}"
    
    def _get_recipient_address(self, customer: Optional[Customer]) -> str:
        """Get recipient address string."""
        if not customer:
            return ""
        
        parts = []
        if customer.is_company:
            parts.append(customer.company_name or "")
        else:
            parts.append(f"{customer.first_name if first_name else ""} {customer.last_name if last_name else ""}".strip())
        
        if customer.address:
            parts.append(customer.address)
        if customer.postcode and customer.city:
            parts.append(f"{customer.postcode} {customer.city}")
        
        return ", ".join(p for p in parts if p)
    
    def _get_service_description(self, invoice: Invoice) -> str:
        """Get service description."""
        if invoice.lines:
            return invoice.lines[0].description
        return ""
    
    def _add_audit_log(self, invoice: Invoice, action: str, old_value: Any, new_value: Any):
        """Add audit log entry."""
        # Convert to clean dict for JSON serialization
        def clean_dict(val):
            if isinstance(val, dict):
                return {k: str(v) for k, v in val.items() if not k.startswith('_')}
            return val
        
        log = AuditLog(
            tenant_id=self.tenant.id,
            invoice_id=invoice.id,
            action=action,
            entity_type="invoice",
            entity_id=invoice.id,
            old_value=json.dumps(clean_dict(old_value)) if old_value else None,
            new_value=json.dumps(clean_dict(new_value)) if new_value else None
        )
        self.db.add(log)
    
    def get_invoice(self, invoice_id: int) -> Optional[Invoice]:
        """Get invoice by ID."""
        return self.db.query(Invoice).filter(
            Invoice.id == invoice_id,
            Invoice.tenant_id == self.tenant.id
        ).first()
    
    def list_invoices(
        self,
        status: Optional[InvoiceStatus] = None,
        customer_id: Optional[int] = None,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Invoice]:
        """List invoices with filters."""
        query = self.db.query(Invoice).filter(
            Invoice.tenant_id == self.tenant.id
        )
        
        if status:
            query = query.filter(Invoice.status == status)
        if customer_id:
            query = query.filter(Invoice.customer_id == customer_id)
        if from_date:
            query = query.filter(Invoice.invoice_date >= from_date)
        if to_date:
            query = query.filter(Invoice.invoice_date <= to_date)
        
        return query.order_by(Invoice.created_at.desc()).limit(limit).offset(offset).all()
    
    def get_payment_status(self, invoice_id: int) -> Dict[str, Any]:
        """Get payment status for invoice."""
        invoice = self.db.query(Invoice).get(invoice_id)
        
        if not invoice:
            raise ValueError(f"Invoice not found: {invoice_id}")
        
        allocations = self.db.query(PaymentAllocation).filter(
            PaymentAllocation.invoice_id == invoice_id
        ).all()
        
        total_paid = sum(a.amount for a in allocations)
        remaining = invoice.total - total_paid
        
        if total_paid == 0:
            status = "unpaid"
        elif remaining <= 0:
            status = "paid"
        else:
            status = "partially_paid"
        
        return {
            "invoice_total": str(invoice.total),
            "total_paid": str(total_paid),
            "remaining": str(remaining),
            "status": status
        }
