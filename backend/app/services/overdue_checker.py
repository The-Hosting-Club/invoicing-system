"""Overdue Invoice Checker."""

from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.db.models import Invoice, Tenant
from app.services.n8n_webhook import webhook, InvoiceEvents


def check_overdue_invoices(db: Session):
    """
    Check for overdue invoices and send notifications.
    Run daily via cron or scheduler.
    """
    today = date.today()
    
    # Find invoices that are past due
    overdue = db.query(Invoice).filter(
        Invoice.status.in_(["ISSUED", "PARTIALLY_PAID"]),
        Invoice.due_date < today
    ).all()
    
    results = []
    for invoice in overdue:
        tenant = db.query(Tenant).get(invoice.tenant_id)
        days_overdue = (today - invoice.due_date).days
        
        # Send webhook
        webhook.send_event_sync(InvoiceEvents.OVERDUE, {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "total": str(invoice.total),
            "due_date": str(invoice.due_date),
            "days_overdue": days_overdue,
            "tenant": tenant.name if tenant else "Unknown"
        })
        
        results.append({
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "days_overdue": days_overdue
        })
    
    return results
