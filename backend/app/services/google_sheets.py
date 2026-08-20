"""Google Sheets Integration for Invoice Log."""

import httpx
from typing import Dict, Any, Optional
from datetime import datetime


class GoogleSheetsLogger:
    """Log invoices to Google Sheets via n8n webhook."""
    
    def __init__(self, webhook_url: str = "https://n8n.srv1024500.hstgr.cloud/webhook/invoice-log"):
        self.webhook_url = webhook_url
    
    async def log_invoice(
        self,
        invoice_number: str,
        tenant_name: str,
        customer_name: str,
        net_amount: str,
        tax_amount: str,
        total_amount: str,
        city_tax: str = "0.00",
        pdf_link: str = "",
        status: str = "issued"
    ) -> bool:
        """Send invoice data to Google Sheets via n8n."""
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            "invoice_number": invoice_number,
            "tenant": tenant_name,
            "customer": customer_name,
            "net": net_amount,
            "tax": tax_amount,
            "total": total_amount,
            "city_tax": city_tax,
            "pdf_link": pdf_link,
            "status": status
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=10.0
                )
                return response.status_code in [200, 201, 204]
        except Exception as e:
            print(f"Google Sheets log error: {e}")
            return False


sheets_logger = GoogleSheetsLogger()
