"""BMD-NTCS Export Service."""

from datetime import date
from typing import Optional
from decimal import Decimal
from sqlalchemy.orm import Session
import hashlib

from app.db.models import Invoice, Tenant, BmdAccountMapping, Export


class BmdExportService:
    """BMD-NTCS export service."""
    
    BUCHCODE_AUSGANGSRECHNUNG = "1"
    STEUERCODE_INLAND = "2"
    STEUERCODE_IG = "9"
    STEUERCODE_REVERSE_CHARGE = "79"
    STEUERCODE_EU_AUSLAND = "19"
    
    def __init__(self, db: Session, tenant: Tenant):
        self.db = db
        self.tenant = tenant
    
    def export(self, from_date: date, to_date: date, output_file: Optional[str] = None) -> str:
        """Export invoices in BMD NTCS format."""
        invoices = self.db.query(Invoice).filter(
            Invoice.tenant_id == self.tenant.id,
            Invoice.invoice_date >= from_date,
            Invoice.invoice_date <= to_date,
            Invoice.status.in_(["ISSUED", "PAID", "PARTIALLY_PAID"])
        ).order_by(Invoice.invoice_date, Invoice.invoice_number).all()
        
        lines = []
        for invoice in invoices:
            mapping = self._get_account_mapping(invoice)
            steuercode = self._get_steuercode(invoice)
            tax_rate = self._get_tax_rate_percentage(invoice)
            
            for line in invoice.lines:
                bmd_line = ";".join([
                    "1",
                    mapping.get("konto", "4000"),
                    mapping.get("gkonto", "2000"),
                    invoice.invoice_number or "",
                    invoice.invoice_date.strftime("%d.%m.%Y") if invoice.invoice_date else "",
                    "R",
                    self.BUCHCODE_AUSGANGSRECHNUNG,
                    str(tax_rate),
                    steuercode,
                    str(line.net_amount),
                    str(line.tax_amount),
                    line.description or "",
                    "",
                    ""
                ])
                lines.append(bmd_line)
        
        header = "satzart;konto;gkonto;belegnr;belegdatum;buchsymbol;buchcode;prozent;steuercode;betrag;steuer;text;extbelegnr;notiz"
        content = header + chr(10) + chr(10).join(lines)
        
        self._log_export(from_date, to_date, len(lines), content)
        
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(content)
        
        return content
    
    def _get_account_mapping(self, invoice: Invoice) -> dict:
        """Get account mapping."""
        service_type = "accommodation"
        if invoice.lines and invoice.lines[0].revenue_account:
            service_type = invoice.lines[0].revenue_account
        
        mapping = self.db.query(BmdAccountMapping).filter(
            BmdAccountMapping.tenant_id == self.tenant.id,
            BmdAccountMapping.service_type == service_type
        ).first()
        
        if mapping:
            return {"konto": mapping.konto, "gkonto": mapping.gkonto}
        return {"konto": "4000", "gkonto": "2000"}
    
    def _get_steuercode(self, invoice: Invoice) -> str:
        """Get BMD steuercode."""
        regime_map = {
            "AT_DOMESTIC": self.STEUERCODE_INLAND,
            "REVERSE_CHARGE_EU": self.STEUERCODE_REVERSE_CHARGE,
            "IG_LIEFERUNG": self.STEUERCODE_IG,
            "SK_DOMESTIC": self.STEUERCODE_INLAND,
            "SK_EFAKTURA": self.STEUERCODE_INLAND,
        }
        return regime_map.get(invoice.regime, self.STEUERCODE_INLAND)
    
    def _get_tax_rate_percentage(self, invoice: Invoice) -> Decimal:
        """Get tax rate as percentage."""
        if invoice.lines and invoice.lines[0].tax_rate_value:
            return invoice.lines[0].tax_rate_value * 100
        return Decimal("0")
    
    def _log_export(self, from_date: date, to_date: date, line_count: int, content: str):
        """Log export."""
        export = Export(
            tenant_id=self.tenant.id,
            export_type="bmd_ntcs",
            period_from=from_date,
            period_to=to_date,
            filename=f"bmd_{from_date}_{to_date}.csv",
            file_hash=hashlib.sha256(content.encode()).hexdigest(),
            line_count=line_count,
            status="completed"
        )
        self.db.add(export)
        self.db.flush()
