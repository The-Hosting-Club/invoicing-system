"""PDF Renderer Service."""

from typing import Dict, Any, Optional
from jinja2 import Environment, FileSystemLoader
from pathlib import Path
from decimal import Decimal


class PdfRenderer:
    """PDF renderer using Jinja2 and WeasyPrint."""
    
    def __init__(self):
        template_dir = Path(__file__).parent.parent / "templates" / "pdf"
        self.env = Environment(loader=FileSystemLoader(str(template_dir)))
    
    def render(
        self,
        template_name: str,
        data: Dict[str, Any],
        output_file: Optional[str] = None
    ) -> bytes:
        """Render PDF from template."""
        template = self.env.get_template(template_name)
        html_content = template.render(**data)
        
        from weasyprint import HTML
        pdf_bytes = HTML(string=html_content).write_pdf()
        
        if output_file:
            with open(output_file, "wb") as f:
                f.write(pdf_bytes)
        
        return pdf_bytes
    
    def render_invoice(
        self,
        invoice_data: Dict[str, Any],
        language: str = "de",
        output_file: Optional[str] = None
    ) -> bytes:
        """Render invoice PDF."""
        template_name = f"invoice_b2b_{language}.html"
        return self.render(template_name, invoice_data, output_file)
    
    def prepare_invoice_data(self, invoice, company, customer) -> Dict[str, Any]:
        """Prepare invoice data for template."""
        lines = []
        for line in invoice.lines:
            lines.append({
                "description": line.description,
                "quantity": str(line.quantity),
                "unit_type": line.unit_type or "Stk",
                "unit_price": str(line.unit_price),
                "net_amount": str(line.net_amount),
                "tax_rate_display": str(int(line.tax_rate_value * 100)) if line.tax_rate_value else "0",
                "tax_amount": str(line.tax_amount),
                "gross_amount": str(line.gross_amount),
            })
        
        return {
            "invoice": {
                "invoice_number": invoice.invoice_number,
                "invoice_date": str(invoice.invoice_date),
                "due_date": str(invoice.due_date) if invoice.due_date else None,
                "subtotal": str(invoice.subtotal),
                "tax_amount": str(invoice.tax_amount),
                "total": str(invoice.total),
                "notes": invoice.notes,
                "lines": lines,
            },
            "company": {
                "name": company.name,
                "address": company.address,
                "city": company.city,
                "postcode": company.postcode,
                "uid_number": company.uid_number,
                "email": company.email,
                "iban": company.iban,
                "bic": company.bic,
                "bank_name": company.bank_name,
            },
            "customer": {
                "name": customer.company_name or f"{customer.first_name} {customer.last_name}".strip(),
                "address": customer.address,
                "city": customer.city,
                "postcode": customer.postcode,
                "uid_number": customer.uid_number,
            }
        }
