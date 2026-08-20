"""
Tests for Tax Calculator.
"""

import pytest
from decimal import Decimal
from datetime import date
from app.services.tax_calculator import TaxCalculator


class TestTaxCalculator:
    """Test tax calculation engine."""
    
    def test_at_20_standard(self, db_session, at_tenant):
        """Test AT 20% standard tax."""
        calc = TaxCalculator(db_session, at_tenant)
        result = calc.calculate(Decimal("100.00"), "AT_20")
        
        assert result.tax_code == "AT_20"
        assert result.tax_rate == Decimal("0.2000")
        assert result.net_amount == Decimal("100.00")
        assert result.tax_amount == Decimal("20.00")
        assert result.gross_amount == Decimal("120.00")
    
    def test_at_10_accommodation(self, db_session, at_tenant):
        """Test AT 10% accommodation tax."""
        calc = TaxCalculator(db_session, at_tenant)
        result = calc.calculate(Decimal("100.00"), "AT_10")
        
        assert result.tax_code == "AT_10"
        assert result.tax_rate == Decimal("0.1000")
        assert result.net_amount == Decimal("100.00")
        assert result.tax_amount == Decimal("10.00")
        assert result.gross_amount == Decimal("110.00")
    
    def test_at_kleinunternehmer(self, db_session, at_tenant):
        """Test AT Kleinunternehmer (0% with note)."""
        calc = TaxCalculator(db_session, at_tenant)
        result = calc.calculate(Decimal("100.00"), "AT_KLEINUNTERNEHMER")
        
        assert result.tax_code == "AT_KLEINUNTERNEHMER"
        assert result.tax_rate == Decimal("0")
        assert result.net_amount == Decimal("100.00")
        assert result.tax_amount == Decimal("0")
        assert result.gross_amount == Decimal("100.00")
        assert "Kleinunternehmer" in result.exempt_reason
    
    def test_reverse_charge_eu(self, db_session, at_tenant):
        """Test Reverse Charge EU (0% with note)."""
        calc = TaxCalculator(db_session, at_tenant)
        result = calc.calculate(Decimal("100.00"), "REVERSE_CHARGE_EU")
        
        assert result.tax_code == "REVERSE_CHARGE_EU"
        assert result.tax_rate == Decimal("0")
        assert result.tax_amount == Decimal("0")
        assert "Reverse Charge" in result.exempt_reason
    
    def test_sk_20_standard(self, db_session, sk_tenant):
        """Test SK 20% standard tax."""
        calc = TaxCalculator(db_session, sk_tenant)
        result = calc.calculate(Decimal("100.00"), "SK_20")
        
        assert result.tax_code == "SK_20"
        assert result.tax_rate == Decimal("0.2000")
        assert result.net_amount == Decimal("100.00")
        assert result.tax_amount == Decimal("20.00")
        assert result.gross_amount == Decimal("120.00")
    
    def test_calculate_from_gross(self, db_session, at_tenant):
        """Test reverse calculation from gross to net."""
        calc = TaxCalculator(db_session, at_tenant)
        result = calc.calculate_from_gross(Decimal("120.00"), "AT_20")
        
        assert result.net_amount == Decimal("100.00")
        assert result.tax_amount == Decimal("20.00")
        assert result.gross_amount == Decimal("120.00")
    
    def test_rounding(self, db_session, at_tenant):
        """Test rounding behavior."""
        calc = TaxCalculator(db_session, at_tenant)
        # 100.00 * 0.10 = 10.00 (exact)
        result = calc.calculate(Decimal("100.00"), "AT_10")
        assert result.tax_amount == Decimal("10.00")
        
        # 100.01 * 0.10 = 10.001 -> 10.00
        result = calc.calculate(Decimal("100.01"), "AT_10")
        assert result.tax_amount == Decimal("10.00")
        
        # 100.05 * 0.10 = 10.005 -> 10.01
        result = calc.calculate(Decimal("100.05"), "AT_10")
        assert result.tax_amount == Decimal("10.01")
    
    def test_invalid_tax_code(self, db_session, at_tenant):
        """Test invalid tax code raises error."""
        calc = TaxCalculator(db_session, at_tenant)
        with pytest.raises(ValueError):
            calc.calculate(Decimal("100.00"), "INVALID_CODE")
    
    def test_get_valid_tax_codes(self, db_session, at_tenant):
        """Test getting valid tax codes."""
        calc = TaxCalculator(db_session, at_tenant)
        codes = calc.get_valid_tax_codes()
        
        assert "AT_20" in codes
        assert "AT_10" in codes
        assert "AT_0" in codes
        assert "AT_KLEINUNTERNEHMER" in codes
