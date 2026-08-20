# Invoicing System — The Hosting Club

Self-hosted Rechnungssystem fuer Kurzzeitvermietung und Property Management.

## Features

- Multi-Tenant: Mehrere Gesellschaften (AT, SK) mit separaten Steuerregimen
- Gaesterechnungen: Kleinbetragsrechnungen (<400 EUR) und Vollrechnungen
- B2B-Rechnungen: Property-Management-Honorare mit UID-Pflicht ab 10.000 EUR
- Ortstaxe Wien: Automatische Berechnung mit historischen Saetzen
- E-Invoicing: Peppol/efaktura (Mock, spaeter echt)
- BMD-Export: NTCS-CSV fuer Steuerberater
- KrossBooking Integration: Reservierungen ziehen, Billing-Daten schreiben

## Schnellstart

    cp .env.example .env
    docker compose up -d
    docker compose exec backend alembic upgrade head
    docker compose exec backend python -m app.scripts.create_admin

## Milestones

- M1: Fundament (aktuell)
- M2: Datenmodell
- M3: Engines + Tests
- M4: Invoice-API
- M5: Dokumente
- M6: Exporte + Reports
- M7: Integrationen
- M8: Betrieb

## Dokumentation

- docs/ANNAHMEN.md — Unbestaetigte Annahmen
- docs/OFFENE_FRAGEN.md — Fragen an Inhaber/Steuerberater
