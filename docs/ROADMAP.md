# Roadmap — Invoicing System

## M1 — Fundament (aktuell)
- [x] Technologieentscheid
- [x] Ordnerstruktur
- [x] docker-compose.yml
- [x] .env.example
- [x] docs/ANNAHMEN.md
- [x] docs/OFFENE_FRAGEN.md
- [x] Roadmap M2-M8

## M2 — Datenmodell
- [ ] Alembic Setup
- [ ] Tabellen: tenants, company_profile, users, roles, permissions
- [ ] Tabellen: customers, suppliers, properties, units, cost_centers, owners
- [ ] Tabellen: reservations, invoices, invoice_lines, credit_notes
- [ ] Tabellen: tax_rates, city_tax_rates, number_series
- [ ] Tabellen: payments, payment_allocations, documents
- [ ] Tabellen: incoming_invoices, extraction_fields
- [ ] Tabellen: audit_log, exports, einvoice_deliveries
- [ ] Seed-Daten: Steuersaetze AT/SK, Ortstaxe-Historie

## M3 — Engines + Tests
- [ ] Steuer-Engine (TaxCalculator)
- [ ] Ortstaxe-Engine (CityTaxCalculator)
- [ ] Paragraph-11-Validator
- [ ] Nummernkreis-Service (NumberSeriesService)
- [ ] Tests fuer alle Engines
- [ ] Concurrency-Test (50 parallele Requests)

## M4 — Invoice-API
- [ ] CRUD Endpunkte
- [ ] Issue als atomare Transaktion
- [ ] Cancel per Gutschrift
- [ ] Idempotency
- [ ] Audit-Log
- [ ] DB-seitige Immutability

## M5 — Dokumente
- [ ] PDF-Rendering DE/EN
- [ ] PDF/A-3 Konvertierung
- [ ] Storage-Service
- [ ] Hash-Berechnung
- [ ] retention_class
- [ ] E-Invoicing Mock

## M6 — Exporte + Reports
- [ ] BMD-NTCS-CSV Export
- [ ] Ortstaxe-Monatsreport
- [ ] Offene-Posten-Liste
- [ ] USt-Uebersicht
- [ ] Rechnungsjournal

## M7 — Integrationen
- [ ] KrossBooking API
- [ ] n8n Webhooks
- [ ] Google Drive Upload
- [ ] Google Sheets Log
- [ ] Payments API

## M8 — Betrieb
- [ ] Admin-UI (Jinja2 + HTMX)
- [ ] Eingangsrechnungs-Inbox
- [ ] Backup/Restore Skripte
- [ ] Monitoring
- [ ] Deployment Runbook
