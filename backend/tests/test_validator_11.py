"""
Tests for §11 Validator.
"""

import pytest
from decimal import Decimal
from datetime import date
from app.services.validator_11 import Validator11


class TestValidator11:
    """Test §11 validator."""
    
    def setup_method(self):
        self.validator = Validator11()
    
    def test_kleinbetragsrechnung_valid(self):
        """Test valid Kleinbetragsrechnung (<= 400 EUR)."""
        result = self.validator.validate(
            gross_amount=Decimal("350.00"),
            issuer_name_address="Test GmbH, Wien",
            service_description="Übernachtung",
            service_date=date(2026, 8, 17),
            invoice_date=date(2026, 8, 17),
            tax_rate=Decimal("0.10")
        )
        
        assert result.is_valid is True
        assert result.invoice_type == "kleinbetragsrechnung"
        assert len(result.errors) == 0
    
    def test_kleinbetragsrechnung_missing_fields(self):
        """Test Kleinbetragsrechnung with missing fields."""
        result = self.validator.validate(
            gross_amount=Decimal("350.00"),
            issuer_name_address="Test GmbH, Wien"
        )
        
        assert result.is_valid is False
        assert len(result.errors) > 0
    
    def test_vollrechnung_valid(self):
        """Test valid Vollrechnung (> 400 EUR)."""
        result = self.validator.validate(
            gross_amount=Decimal("500.00"),
            net_amount=Decimal("454.55"),
            tax_amount=Decimal("45.45"),
            tax_rate=Decimal("0.10"),
            issuer_name_address="Test GmbH, Wien",
            recipient_name_address="Kunde GmbH, Berlin",
            service_description="Property Management",
            service_period_from=date(2026, 8, 1),
            service_period_to=date(2026, 8, 31),
            invoice_date=date(2026, 8, 31),
            invoice_number="PM-2026-0001",
            issuer_uid="ATU12345678"
        )
        
        assert result.is_valid is True
        assert result.invoice_type == "vollrechnung"
        assert len(result.errors) == 0
    
    def test_vollrechnung_missing_uid(self):
        """Test Vollrechnung with missing issuer UID."""
        result = self.validator.validate(
            gross_amount=Decimal("500.00"),
            net_amount=Decimal("454.55"),
            tax_amount=Decimal("45.45"),
            tax_rate=Decimal("0.10"),
            issuer_name_address="Test GmbH, Wien",
            recipient_name_address="Kunde GmbH, Berlin",
            service_description="Property Management",
            service_date=date(2026, 8, 31),
            invoice_date=date(2026, 8, 31),
            invoice_number="PM-2026-0001"
        )
        
        assert result.is_valid is False
        assert any("UID" in e for e in result.errors)
    
    def test_uid_pflicht_ab_10000(self):
        """Test UID requirement for amounts >= 10,000 EUR."""
        result = self.validator.validate(
            gross_amount=Decimal("10000.00"),
            net_amount=Decimal("9090.91"),
            tax_amount=Decimal("909.09"),
            tax_rate=Decimal("0.10"),
            issuer_name_address="Test GmbH, Wien",
            recipient_name_address="Kunde GmbH, Berlin",
            service_description="Property Management",
            service_date=date(2026, 8, 31),
            invoice_date=date(2026, 8, 31),
            invoice_number="PM-2026-0001",
            issuer_uid="ATU12345678"
            # recipient_uid missing!
        )
        
        assert result.is_valid is False
        assert any("Empfänger-UID" in e for e in result.errors)
    
    def test_uid_not_required_below_10000(self):
        """Test UID not required for amounts < 10,000 EUR."""
        result = self.validator.validate(
            gross_amount=Decimal("9999.99"),
            net_amount=Decimal("9090.90"),
            tax_amount=Decimal("909.09"),
            tax_rate=Decimal("0.10"),
            issuer_name_address="Test GmbH, Wien",
            recipient_name_address="Kunde GmbH, Berlin",
            service_description="Property Management",
            service_date=date(2026, 8, 31),
            invoice_date=date(2026, 8, 31),
            invoice_number="PM-2026-0001",
            issuer_uid="ATU12345678"
        )
        
        assert result.is_valid is True
    
    def test_summenfehler(self):
        """Test sum error detection."""
        result = self.validator.validate(
            gross_amount=Decimal("500.00"),
            net_amount=Decimal("454.55"),
            tax_amount=Decimal("50.00"),  # Wrong! Should be 45.45
            tax_rate=Decimal("0.10"),
            issuer_name_address="Test GmbH, Wien",
            recipient_name_address="Kunde GmbH, Berlin",
            service_description="Property Management",
            service_date=date(2026, 8, 31),
            invoice_date=date(2026, 8, 31),
            invoice_number="PM-2026-0001",
            issuer_uid="ATU12345678"
        )
        
        assert result.is_valid is False
        assert any("Summenfehler" in e for e in result.errors)
    
    def test_force_full_invoice(self):
        """Test forcing full invoice for small amount."""
        result = self.validator.validate(
            gross_amount=Decimal("100.00"),
            issuer_name_address="Test GmbH, Wien",
            service_description="Service",
            service_date=date(2026, 8, 17),
            invoice_date=date(2026, 8, 17),
            force_full_invoice=True
        )
        
        assert result.invoice_type == "vollrechnung"
        # Should have errors for missing required fields
        assert len(result.errors) > 0
    
    def test_is_kleinbetragsrechnung(self):
        """Test Kleinbetragsrechnung detection."""
        assert self.validator.is_kleinbetragsrechnung(Decimal("400.00")) is True
        assert self.validator.is_kleinbetragsrechnung(Decimal("400.01")) is False
    
    def test_requires_recipient_uid(self):
        """Test recipient UID requirement."""
        assert self.validator.requires_recipient_uid(Decimal("10000.00")) is True
        assert self.validator.requires_recipient_uid(Decimal("9999.99")) is False
