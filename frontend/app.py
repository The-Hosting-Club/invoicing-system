from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import Optional
import httpx

app = FastAPI()
templates = Jinja2Templates(directory="/app/frontend/templates")
API_BASE = "http://backend:8000/api/v1"

async def api_get(path):
    async with httpx.AsyncClient() as c:
        return (await c.get(f"{API_BASE}{path}")).json()

async def api_post(path, data):
    async with httpx.AsyncClient() as c:
        return (await c.post(f"{API_BASE}{path}", json=data)).json()

def ok(msg):
    return HTMLResponse(f'<div class="alert alert-success">{msg}</div>')

def err(msg):
    return HTMLResponse(f'<div class="alert alert-error">{msg}</div>')

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    tenants = await api_get("/tenants")
    invoices = await api_get("/invoices?limit=10")
    inv = invoices.get("invoices", [])
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "stats": {"open": len([i for i in inv if i.get("status") in ["issued","partially_paid"]]),
                  "open_amount": "0.00", "this_month": "0.00", "tenants": len(tenants.get("tenants", []))},
        "recent_invoices": inv,
    })

@app.get("/invoices", response_class=HTMLResponse)
async def invoice_list(request: Request, tenant_id: Optional[int]=None, status: Optional[str]=None):
    q = []
    if tenant_id: q.append(f"tenant_id={tenant_id}")
    if status: q.append(f"status={status}")
    query = "?" + "&".join(q) if q else ""
    invoices = await api_get(f"/invoices{query}")
    tenants = await api_get("/tenants")
    return templates.TemplateResponse("invoices/list.html", {
        "request": request,
        "invoices": invoices.get("invoices", []),
        "tenants": tenants.get("tenants", []),
    })

@app.get("/invoices/new", response_class=HTMLResponse)
async def new_invoice_form(request: Request):
    tenants = await api_get("/tenants")
    customers = await api_get("/customers")
    return templates.TemplateResponse("invoices/new.html", {
        "request": request,
        "tenants": tenants.get("tenants", []),
        "customers": customers.get("customers", []),
        "series": [],
    })

@app.post("/invoices", response_class=HTMLResponse)
async def create_invoice(request: Request, tenant_id: int=Form(...), customer_id: int=Form(...),
                          series_key: Optional[str]=Form(None), notes: Optional[str]=Form(None),
                          internal_notes: Optional[str]=Form(None)):
    fd = await request.form()
    lines = []
    i = 1
    while f"line_desc_{i}" in fd:
        lines.append({"description": fd[f"line_desc_{i}"], "quantity": float(fd[f"line_qty_{i}"]),
                       "unit": fd[f"line_unit_{i}"], "unit_price": float(fd[f"line_price_{i}"]),
                       "tax_code": fd[f"line_tax_{i}"]})
        i += 1
    data = {"tenant_id": tenant_id, "customer_id": customer_id, "series_key": series_key, "lines": lines, "notes": notes, "internal_notes": internal_notes}
    try:
        r = await api_post("/invoices/service", data)
        return ok(f"Rechnung erstellt! ID: {r.get('id')}")
    except Exception as e:
        return err(f"Fehler: {e}")

@app.post("/invoices/{invoice_id}/issue", response_class=HTMLResponse)
async def issue_invoice(invoice_id: int):
    try:
        r = await api_post(f"/invoices/{invoice_id}/issue", {})
        return ok(f"Rechnung {r.get('invoice_number')} finalisiert!")
    except Exception as e:
        return err(f"Fehler: {e}")

@app.get("/customers", response_class=HTMLResponse)
async def customer_list(request: Request):
    customers = await api_get("/customers")
    return templates.TemplateResponse("customers/list.html", {"request": request, "customers": customers.get("customers", [])})

@app.get("/incoming", response_class=HTMLResponse)
async def incoming_list(request: Request):
    invoices = await api_get("/incoming-invoices")
    return templates.TemplateResponse("incoming/list.html", {
        "request": request,
        "invoices": invoices.get("invoices", []),
    })

@app.get("/incoming/new", response_class=HTMLResponse)
async def incoming_new(request: Request):
    return templates.TemplateResponse("incoming/new.html", {"request": request})

@app.post("/incoming/upload", response_class=HTMLResponse)
async def incoming_upload(request: Request, file: str=Form(""), supplier_name: Optional[str]=Form(None),
                           invoice_number: Optional[str]=Form(None), total: Optional[float]=Form(None),
                           invoice_date: Optional[str]=Form(None), notes: Optional[str]=Form(None)):
    data = {"supplier_name": supplier_name, "invoice_number": invoice_number,
            "total": total, "invoice_date": invoice_date, "notes": notes, "source": "manual"}
    try:
        r = await api_post("/incoming-invoices", data)
        return ok(f"Eingangsrechnung erstellt! ID: {r.get('id')}")
    except Exception as e:
        return err(f"Fehler: {e}")
