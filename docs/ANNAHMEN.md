# Annahmen — Invoicing System

Dokumentiert alle Annahmen, die noch nicht verifiziert sind.
Markiert mit **NEEDS VERIFICATION** — müssen vor Go-Live bestätigt werden.

---

## Steuerliche Annahmen

### AT Steuersätze
- **Annahme**: Standard-Steuersätze sind 20% (AT_20), 13% (AT_13), 10% (AT_10)
- **Anwendung**: Beherbergung = 10% (AT_10)
- **NEEDS VERIFICATION**: Sind diese Sätze für meine Leistungen korrekt?

### Ortstaxe Wien
- **Annahme**: 3,2% bis 30.06.2026, 5% ab 01.07.2026
- **Quelle**: Wiener Tourismusverbands-Information
- **NEEDS VERIFICATION**: Sind die Daten und Sätze korrekt?

### Kleinunternehmerregelung AT
- **Annahme**: Grenze 55.000 EUR netto pro Kalenderjahr (§ 6 Abs. 1 Z 27 UStG)
- **Toleranz**: +10% bis 60.500 EUR
- **NEEDS VERIFICATION**: Ist eine meiner Gesellschaften Kleinunternehmer?

### Kleinbetragsrechnung AT
- **Annahme**: Grenze 400 EUR brutto
- **NEEDS VERIFICATION**: Ist der Schwellenwert korrekt?

### UID-Pflicht ab 10.000 EUR
- **Annahme**: Empfänger-UID ist Pflicht bei Bruttobetrag >= 10.000 EUR
- **NEEDS VERIFICATION**: Gilt das für B2B oder auch B2C?

### Reverse Charge EU
- **Annahme**: Steuersatz 0%, Pflichthinweis, beide UIDs Pflicht
- **NEEDS VERIFICATION**: Welcher exakte Hinweistext ist vorgeschrieben?

### Innergemeinschaftliche Lieferung
- **Annahme**: Steuerfrei, Pflichthinweis, beide UIDs Pflicht
- **NEEDS VERIFICATION**: Welcher exakte Hinweistext?

---

## Slowakei

### SK Steuersätze
- **Annahme**: Standard 20%, ermäßigt 10%
- **NEEDS VERIFICATION**: Welche Sätze gelten für meine Leistungen?

### SK E-Invoicing
- **Annahme**: Pflicht ab 01.01.2027 für B2B
- **NEEDS VERIFICATION**: Stimmt das Datum? Gilt es auch für kleine Unternehmen?

### SK Aufbewahrung
- **Annahme**: 10 Jahre nach dem Jahr der Rechnung
- **NEEDS VERIFICATION**: Gibt es Sonderregelungen?

---

## Nummernkreise

### Format
- **Annahme**: {PREFIX}-{YYYY}-{SEQ:04d}
- **Beispiele**: PM-2026-0001, GAST-2026-0001
- **NEEDS VERIFICATION**: Welche Präfixe werden gewünscht?

---

## BMD Export

### Format
- **Annahme**: BMD NTCS (Semikolon-getrennt)
- **NEEDS VERIFICATION**: Nutzt der Steuerberater BMD NTCS oder BMD Belege Online?

---

## Zahlungen

### Barzahlungen
- **Annahme**: Keine Barzahlungen in diesem System (keine RKSV-Kasse)
- **NEEDS VERIFICATION**: Werden Barzahlungen über eine externe Kasse abgewickelt?

---

## E-Invoicing Provider

### Peppol-Zustelldienst
- **Annahme**: Noch kein Provider ausgewählt, Mock-Implementierung
- **NEEDS VERIFICATION**: Welcher zertifizierte Zustelldienst soll genutzt werden?

---

## Aufbewahrung

### Fristen
- **AT**: 7 Jahre (Belege), 22 Jahre (Grundstück-bezogen)
- **SK**: 10 Jahre
- **NEEDS VERIFICATION**: Sind diese Fristen korrekt?

---

## Letzte Aktualisierung
Erstellt: 2026-08-19
