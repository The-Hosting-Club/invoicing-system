"""n8n Webhook Integration."""

import httpx
import json
from typing import Dict, Any, Optional
from datetime import datetime


class N8nWebhook:
    """Send webhooks to n8n for invoice events."""
    
    def __init__(self, base_url: str = "https://n8n.srv1024500.hstgr.cloud/webhook"):
        self.base_url = base_url
    
    async def send_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        webhook_id: Optional[str] = None
    ) -> bool:
        """
        Send webhook event to n8n.
        
        Args:
            event_type: Event type (e.g., invoice.created, invoice.issued)
            data: Event data
            webhook_id: Optional specific webhook ID
        
        Returns:
            True if sent successfully
        """
        url = f"{self.base_url}/{webhook_id or event_type}"
        
        payload = {
            "event": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    timeout=10.0
                )
                return response.status_code in [200, 201, 204]
        except Exception as e:
            print(f"Webhook error: {e}")
            return False
    
    def send_event_sync(
        self,
        event_type: str,
        data: Dict[str, Any],
        webhook_id: Optional[str] = None
    ) -> bool:
        """Synchronous version of send_event."""
        url = f"{self.base_url}/{webhook_id or event_type}"
        
        payload = {
            "event": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }
        
        try:
            response = httpx.post(
                url,
                json=payload,
                timeout=10.0
            )
            return response.status_code in [200, 201, 204]
        except Exception as e:
            print(f"Webhook error: {e}")
            return False


# Event types
class InvoiceEvents:
    CREATED = "invoice.created"
    APPROVED = "invoice.approved"
    ISSUED = "invoice.issued"
    DELIVERED = "invoice.delivered"
    DELIVERY_FAILED = "invoice.delivery_failed"
    OVERDUE = "invoice.overdue"
    PAID = "invoice.paid"
    CANCELLED = "invoice.cancelled"
    PAYMENT_RECEIVED = "payment.received"
    INCOMING_REQUIRES_REVIEW = "incoming_invoice.requires_review"


# Singleton instance
webhook = N8nWebhook()
