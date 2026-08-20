"""
Paragraph 11 Validator (Austrian Invoice Requirements).

Validates invoices against Austrian legal requirements.
TAX-REVIEW: Verify all thresholds and requirements with tax advisor.
"""

from decimal import Decimal
from datetime import date
from typing import List, Optional
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """Validation result."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    invoice_type: str  # "kleinbetragsrechnung", "vollrechnung"


class Validator11:
    """
    Austrian §11 UStG invoice validator.
    
    TAX-REVIEW: Verify thresholds and requirements with tax advisor.
    
    Rules:
    - Kleinbetragsrechnung (<= 400 EUR brutto): 6 required fields
    - Vollrechnung (> 400 EUR brutto): Full requirements
    - UID-Pflicht ab 10.000 EUR brutto
    """
    
    # Thresholds
    KLEINBETRAGSGRENZE = Decimal("400.00")  # EUR brutto
    UID_PFLICHT_GRENZE = Decimal("10000.00")  # EUR brutto
    
    # Required fields for Kleinbetragsrechnung
    KLEINBETRAG_REQUIRED = [
        "issuer_name_address",  # Name und Anschrift des Ausstellers
        "service_description",  # Menge und Bezeichnung der Leistung
        "service_date",  # Liefer- oder Leistungsdatum
        "gross_amount",  # Bruttobetrag
        "tax_rate_percent",  # Steuersatz in Prozent
        "invoice_date",  # Ausstellungsdatum
    ]
    
    # Required fields for Vollrechnung
    VOLLRECHNUNG_REQUIRED = [
        "issuer_name_address",  # Name und Anschrift des Ausstellers
        "recipient_name_address",  # Name und Anschrift des Empfängers
        "service_description",  # Menge und Bezeichnung der Leistung
        "service_date",  # Leistungsdatum oder Leistungszeitraum
        "net_amount",  # Entgelt netto
        "tax_rate",  # Steuersatz
        "tax_amount",  # Steuerbetrag absolut
        "invoice_date",  # Ausstellungsdatum
        "invoice_number",  # Fortlaufende Rechnungsnummer
        "issuer_uid",  # UID-Nummer des Ausstellers
    ]
    
    def validate(
        self,
        gross_amount: Decimal,
        net_amount: Optional[Decimal] = None,
        tax_amount: Optional[Decimal] = None,
        tax_rate: Optional[Decimal] = None,
        issuer_name_address: Optional[str] = None,
        recipient_name_address: Optional[str] = None,
        service_description: Optional[str] = None,
        service_date: Optional[date] = None,
        invoice_date: Optional[date] = None,
        invoice_number: Optional[str] = None,
        issuer_uid: Optional[str] = None,
        recipient_uid: Optional[str] = None,
        regime: str = "AT_DOMESTIC",
        force_full_invoice: bool = False
    ) -> ValidationResult:
        """
        Validate invoice against §11 requirements.
        
        Returns:
            ValidationResult with is_valid, errors, warnings, invoice_type
        """
        errors = []
        warnings = []
        
        # Determine invoice type
        if force_full_invoice or gross_amount > self.KLEINBETRAGSGRENZE:
            invoice_type = "vollrechnung"
            required = self.VOLLRECHNUNG_REQUIRED
        else:
            invoice_type = "kleinbetragsrechnung"
            required = self.KLEINBETRAG_REQUIRED
        
        # Check required fields
        if not issuer_name_address:
            errors.append("Name und Anschrift des Ausstellers fehlt")
        
        if not service_description:
            errors.append("Menge und Bezeichnung der Leistung fehlt")
        
        if not service_date:
            errors.append("Leistungsdatum oder Leistungszeitraum fehlt")
        
        if not invoice_date:
            errors.append("Ausstellungsdatum fehlt")
        
        if invoice_type == "vollrechnung":
            if not recipient_name_address:
                errors.append("Name und Anschrift des Empfängers fehlt")
            
            if not invoice_number:
                errors.append("Fortlaufende Rechnungsnummer fehlt")
            
            if not issuer_uid:
                errors.append("UID-Nummer des Ausstellers fehlt")
            
            if net_amount is None:
                errors.append("Nettobetrag fehlt")
            
            if tax_rate is None:
                errors.append("Steuersatz fehlt")
            
            if tax_amount is None:
                errors.append("Steuerbetrag fehlt")
            
            # Check sum: net + tax = gross
            if net_amount is not None and tax_amount is not None:
                expected_gross = net_amount + tax_amount
                if abs(expected_gross - gross_amount) > Decimal("0.01"):
                    errors.append(f"Summenfehler: netto ({net_amount}) + USt ({tax_amount}) = {expected_gross}, aber brutto = {gross_amount}")
        
        # UID-Pflicht ab 10.000 EUR brutto
        if gross_amount >= self.UID_PFLICHT_GRENZE:
            if not recipient_uid:
                errors.append(f"Empfänger-UID fehlt (Pflicht ab {self.UID_PFLICHT_GRENZE} EUR brutto)")
        
        # Warnings
        if invoice_type == "kleinbetragsrechnung":
            if gross_amount > self.KLEINBETRAGSGRENZE * Decimal("0.9"):
                warnings.append(f"Bruttobetrag ({gross_amount}) nähert sich der Grenze ({self.KLEINBETRAGSGRENZE})")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            invoice_type=invoice_type
        )
    
    def is_kleinbetragsrechnung(self, gross_amount: Decimal) -> bool:
        """Check if invoice qualifies as Kleinbetragsrechnung."""
        return gross_amount <= self.KLEINBETRAGSGRENZE
    
    def requires_recipient_uid(self, gross_amount: Decimal) -> bool:
        """Check if invoice requires recipient UID."""
        return gross_amount >= self.UID_PFLICHT_GRENZE
