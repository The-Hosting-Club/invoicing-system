"""API v1 router."""

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date

from app.db.base import get_db
from app.db.models import Tenant, Invoice, InvoiceStatus, Customer
from app.services.invoice_service import InvoiceService
from app.services.bmd_export import BmdExportService

api_router = APIRouter()


def get_tenant(db: Session = Depends(get_db)) -> Tenant:
    """Get current tenant (simplified - would use JWT in production)."""
    tenant = db.query(Tenant).filter(Tenant.active == True).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="No active tenant found")
    return tenant


@api_router.get("/ping")
async def ping():
    """Ping endpoint."""
    return {"pong": True, "version": "v1"}


@api_router.get("/invoices")
async def list_invoices(
    tenant_id: Optional[int] = None,
    status: Optional[str] = None,
    customer_id: Optional[int] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_tenant)
):
    """List invoices."""
    service = InvoiceService(db, tenant)
    
    invoice_status = InvoiceStatus(status) if status else None
    
    invoices = service.list_invoices(
        status=invoice_status,
        customer_id=customer_id,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset
    )
    
    return {
        "invoices": [
            {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "status": inv.status.value,
                "invoice_date": str(inv.invoice_date),
                "total": str(inv.total),
                "currency": inv.currency,
                "customer_id": inv.customer_id,
            }
            for inv in invoices
        ],
        "count": len(invoices)
    }


@api_router.post("/invoices")
async def create_invoice(
    data: dict,
    idempotency_key: Optional[str] = Header(None),
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_tenant)
):
    """Create new invoice."""
    service = InvoiceService(db, tenant)
    
    invoice = service.create_invoice(
        customer_id=data.get("customer_id"),
        reservation_id=data.get("reservation_id"),
        series_key=data.get("series_key", "GAST"),
        lines=data.get("lines"),
        notes=data.get("notes"),
        internal_notes=data.get("internal_notes")
    )
    
    db.commit()
    
    return {
        "id": invoice.id,
        "invoice_number": invoice.invoice_number,
        "status": invoice.status.value,
        "total": str(invoice.total)
    }


@api_router.post("/invoices/{invoice_id}/issue")
async def issue_invoice(
    invoice_id: int,
    db: Session = Depends(get_db)
):
    """Issue invoice (atomically)."""
    # Get invoice to find tenant
    invoice = db.query(Invoice).get(invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    tenant = db.query(Tenant).get(invoice.tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    service = InvoiceService(db, tenant)
    
    try:
        invoice = service.issue_invoice(invoice_id)
        db.commit()
        
        return {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "status": invoice.status.value,
            "total": str(invoice.total)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@api_router.post("/invoices/{invoice_id}/cancel")
async def cancel_invoice(
    invoice_id: int,
    data: dict = {},
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_tenant)
):
    """Cancel invoice (via credit note)."""
    service = InvoiceService(db, tenant)
    
    try:
        invoice = service.cancel_invoice(invoice_id, data.get("reason"))
        db.commit()
        
        return {
            "id": invoice.id,
            "status": invoice.status.value,
            "message": "Invoice cancelled via credit note"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@api_router.get("/invoices/{invoice_id}/validate")
async def validate_invoice(
    invoice_id: int,
    force_full_invoice: bool = False,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_tenant)
):
    """Validate invoice against §11 requirements."""
    service = InvoiceService(db, tenant)
    
    try:
        result = service.validate_invoice(invoice_id, force_full_invoice)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@api_router.get("/export/bmd")
async def export_bmd(
    from_date: date,
    to_date: date,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_tenant)
):
    """Export invoices in BMD NTCS format."""
    service = BmdExportService(db, tenant)
    
    content = service.export(from_date, to_date)
    
    db.commit()
    
    return {
        "content": content,
        "format": "bmd_ntcs"
    }


@api_router.get("/reports/city-tax")
async def city_tax_report(
    month: str,
    property_id: Optional[int] = None,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_tenant)
):
    """City tax monthly report."""
    # TODO: Implement city tax report
    return {
        "month": month,
        "property_id": property_id,
        "message": "Not yet implemented"
    }




@api_router.post("/invoices/service")
async def create_service_invoice(
    data: dict,
    db: Session = Depends(get_db)
):
    """Create B2B service invoice (IT, repairs, maintenance)."""
    tenant_id = data.get("tenant_id")
    if not tenant_id:
        raise HTTPException(status_code=400, detail="tenant_id required")
    
    tenant = db.query(Tenant).get(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    service = InvoiceService(db, tenant)
    
    invoice = service.create_invoice(
        customer_id=data.get("customer_id"),
        series_key=data.get("series_key", tenant.company_profiles[0].default_series_prefix if tenant.company_profiles else "INV"),
        lines=data.get("lines"),
        notes=data.get("notes"),
        internal_notes=data.get("internal_notes")
    )
    
    db.commit()
    
    return {
        "id": invoice.id,
        "status": invoice.status.value,
        "total": str(invoice.total),
        "tenant": tenant.name
    }


@api_router.get("/customers")
async def list_customers(
    tenant_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """List customers."""
    query = db.query(Customer)
    if tenant_id:
        query = query.filter(Customer.tenant_id == tenant_id)
    
    customers = query.all()
    return {
        "customers": [
            {
                "id": c.id,
                "name": c.company_name or f"{c.first_name} {c.last_name}".strip(),
                "is_company": c.is_company,
                "uid_number": c.uid_number,
                "tenant_id": c.tenant_id
            }
            for c in customers
        ]
    }


@api_router.post("/customers")
async def create_customer(
    data: dict,
    db: Session = Depends(get_db)
):
    """Create customer."""
    customer = Customer(
        tenant_id=data.get("tenant_id"),
        is_company=data.get("is_company", True),
        company_name=data.get("company_name"),
        first_name=data.get("first_name"),
        last_name=data.get("last_name"),
        email=data.get("email"),
        phone=data.get("phone"),
        address=data.get("address"),
        city=data.get("city"),
        postcode=data.get("postcode"),
        country=data.get("country", "AT"),
        uid_number=data.get("uid_number"),
        language=data.get("language", "de")
    )
    db.add(customer)
    db.commit()
    
    return {
        "id": customer.id,
        "name": customer.company_name or f"{customer.first_name} {customer.last_name}".strip()
    }




@api_router.get("/invoices/{invoice_id}/pdf")
async def generate_invoice_pdf(
    invoice_id: int,
    db: Session = Depends(get_db)
):
    """Generate PDF for invoice."""
    from app.services.pdf_renderer import PdfRenderer
    from fastapi.responses import Response
    
    invoice = db.query(Invoice).get(invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    tenant = db.query(Tenant).get(invoice.tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    customer = db.query(Customer).get(invoice.customer_id) if invoice.customer_id else None
    
    # Get company profile
    company = None
    if tenant.company_profiles:
        company = tenant.company_profiles[0]
    
    if not company:
        raise HTTPException(status_code=400, detail="Company profile not found")
    
    renderer = PdfRenderer()
    data = renderer.prepare_invoice_data(invoice, company, customer or Customer(company_name=""))
    pdf_bytes = renderer.render_invoice(data)
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={invoice.invoice_number}.pdf"}
    )




@api_router.get("/incoming-invoices")
async def list_incoming_invoices(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List incoming invoices."""
    from app.db.models import IncomingInvoice
    query = db.query(IncomingInvoice)
    if status:
        query = query.filter(IncomingInvoice.status == status)
    invoices = query.order_by(IncomingInvoice.created_at.desc()).limit(100).all()
    return {
        "invoices": [
            {
                "id": inv.id,
                "supplier_name": inv.supplier_name,
                "invoice_number": inv.invoice_number,
                "invoice_date": str(inv.invoice_date) if inv.invoice_date else None,
                "total": str(inv.total) if inv.total else None,
                "currency": inv.currency,
                "status": inv.status,
                "source": inv.source,
            }
            for inv in invoices
        ]
    }


@api_router.post("/incoming-invoices")
async def create_incoming_invoice(
    data: dict,
    db: Session = Depends(get_db)
):
    """Create incoming invoice (manual entry or extracted data)."""
    from app.db.models import IncomingInvoice
    
    invoice = IncomingInvoice(
        tenant_id=data.get("tenant_id", 1),
        supplier_name=data.get("supplier_name"),
        invoice_number=data.get("invoice_number"),
        invoice_date=data.get("invoice_date"),
        total=data.get("total"),
        currency=data.get("currency", "EUR"),
        status="pending_review",
        source=data.get("source", "manual"),
        notes=data.get("notes")
    )
    db.add(invoice)
    db.commit()
    
    return {
        "id": invoice.id,
        "status": invoice.status,
        "message": "Eingangsrechnung erstellt"
    }




@api_router.post("/payments")
async def create_payment(
    data: dict,
    db: Session = Depends(get_db)
):
    """Record a payment and allocate to invoice."""
    from app.db.models import Payment, PaymentAllocation
    
    # Create payment
    payment = Payment(
        tenant_id=data.get("tenant_id", 1),
        payment_date=data.get("payment_date", date.today().isoformat()),
        amount=data.get("amount"),
        currency=data.get("currency", "EUR"),
        method=data.get("method", "bank_transfer"),
        reference=data.get("reference"),
        notes=data.get("notes"),
        source="manual"
    )
    db.add(payment)
    db.flush()
    
    # Allocate to invoice if specified
    invoice_id = data.get("invoice_id")
    if invoice_id:
        allocation = PaymentAllocation(
            payment_id=payment.id,
            invoice_id=invoice_id,
            amount=data.get("amount")
        )
        db.add(allocation)
        
        # Update invoice status
        invoice = db.query(Invoice).get(invoice_id)
        if invoice:
            total_paid = sum(a.amount for a in db.query(PaymentAllocation).filter(
                PaymentAllocation.invoice_id == invoice_id
            ).all()) + data.get("amount", 0)
            
            if total_paid >= invoice.total:
                invoice.status = "PAID"
                invoice.paid_at = date.today()
            elif total_paid > 0:
                invoice.status = "PARTIALLY_PAID"
    
    db.commit()
    
    return {
        "id": payment.id,
        "amount": str(payment.amount),
        "status": "created"
    }


@api_router.get("/payments")
async def list_payments(
    tenant_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """List payments."""
    from app.db.models import Payment
    query = db.query(Payment)
    if tenant_id:
        query = query.filter(Payment.tenant_id == tenant_id)
    payments = query.order_by(Payment.created_at.desc()).limit(100).all()
    
    return {
        "payments": [
            {
                "id": p.id,
                "payment_date": str(p.payment_date),
                "amount": str(p.amount),
                "currency": p.currency,
                "method": p.method.value if p.method else None,
                "reference": p.reference,
            }
            for p in payments
        ]
    }


@api_router.get("/tenants")
async def list_tenants(db: Session = Depends(get_db)):
    """List all tenants (companies)."""
    tenants = db.query(Tenant).filter(Tenant.active == True).all()
    return {
        "tenants": [
            {
                "id": t.id,
                "name": t.name,
                "country": t.country.value if t.country else None,
                "uid_number": t.uid_number,
                "is_kleinunternehmer": t.is_kleinunternehmer
            }
            for t in tenants
        ]
    }


@api_router.get("/health")
async def health():
    """Health check."""
    return {"status": "healthy", "service": "invoicing"}
