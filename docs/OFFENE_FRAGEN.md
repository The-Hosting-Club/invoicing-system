# Offene Fragen — Invoicing System

Diese Fragen müssen vor Go-Live beantwortet werden.
Verantwortlich: Inhaber + Steuerberater

---

## Gesellschaften

1. **Welche Gesellschaft fakturiert welche Rechnungsart?**
   - AT-Gesellschaft: Gäste + Eigentümer?
   - SK-Gesellschaft: Nur SK-Objekte? Oder auch AT?

2. **Ist eine der Gesellschaften Kleinunternehmer?**
   - Falls ja: welche?
   - Wurde die 55.000 EUR Grenze in 2025/2026 bereits erreicht?

3. **Welche Gesellschaft hat welche UID?**
   - AT: ATUxxxxxxxx
   - SK: IČ DPH (SKxxxxxxxx)

---

## Steuerberater

4. **BMD NTCS oder BMD Belege Online?**
   - Export-Format muss angepasst werden

5. **Welche Kontenrahmen?**
   - Mapping von Leistungsarten zu Sachkonten/Gegenkonten

6. **USt-VA: monatlich oder vierteljährlich?**

7. **Wer prüft die Rechnungen vor dem Versand?**
   - Freigabe-Workflow nötig?

---

## E-Invoicing

8. **Welcher Peppol-Zustelldienst für SK?**
   - Anbieter-Name + Doku-Link

9. **Soll Peppol auch für AT B2B genutzt werden?**
   - Derzeit keine Pflicht, aber optional

---

## Zahlungen

10. **Werden Barzahlungen angenommen?**
    - Falls ja: über welche zertifizierte RKSV-Kasse?

11. **Welche Zahlungsarten werden akzeptiert?**
    - Überweisung, Kreditkarte, PayPal, etc.?

12. **Zahlungsziel: Standard 14 Tage? Oder anders?**

---

## Nummernkreise

13. **Welche Präfixe gewünscht?**
    - Vorschlag: GAST, PM, SK
    - Objektbezogen: ST921, etc.?

14. **Sollen Nummernkreise pro Objekt oder pro Gesellschaft sein?**

---

## Rechnungsvorlagen

15. **Logo-Datei(n) für jede Gesellschaft?**

16. **Bankverbindung(en) für jede Gesellschaft?**

17. **Rechtliche Hinweise/Footer-Texte?**

18. **Sprache: Deutsch für AT, Englisch für internationale Gäste?**

---

## Ortstaxe

19. **Meldung an Wiener Tourismusverband: manuell oder automatisch?**

20. **Abfuhr: manuell oder soll das System Überweisungen vorbereiten?**

---

## Sonstiges

21. **Google Drive Ordnerstruktur: wie organisiert?**

22. **n8n Workflows: welche Webhooks werden benötigt?**

23. **Monitoring: wer bekommt Alerts bei Fehlern?**

---

## Priorisierung

| # | Frage | Verantwortlich | Deadline |
|---|-------|---------------|----------|
| 1 | Gesellschaft-Zuordnung | Inhaber | vor M4 |
| 2 | Kleinunternehmer? | Steuerberater | vor M4 |
| 4 | BMD Format | Steuerberater | vor M6 |
| 8 | Peppol Provider | Inhaber | vor M7 |
| 10 | Barzahlung? | Inhaber | vor M4 |

---

## Letzte Aktualisierung
Erstellt: 2026-08-19
