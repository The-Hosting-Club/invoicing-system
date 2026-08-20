"""
Tests for City Tax Calculator.
"""

import pytest
from decimal import Decimal
from datetime import date
from app.services.city_tax_calculator import CityTaxCalculator


class TestCityTaxCalculator:
    """Test city tax calculation engine."""
    
    def test_wien_3_percent(self, db_session, at_tenant):
        """Test Wien 3.2% city tax (before July 2026)."""
        calc = CityTaxCalculator(db_session, at_tenant)
        result = calc.calculate(
            gross_amount=Decimal("100.00"),
            service_date=date(2026, 6, 15),
            city="Wien",
            country="AT"
        )
        
        assert result.tax_rate == Decimal("0.0320")
        assert result.tax_amount == Decimal("3.20")
        assert result.base_amount == Decimal("100.00")
    
    def test_wien_5_percent(self, db_session, at_tenant):
        """Test Wien 5% city tax (from July 2026)."""
        calc = CityTaxCalculator(db_session, at_tenant)
        result = calc.calculate(
            gross_amount=Decimal("100.00"),
            service_date=date(2026, 7, 1),
            city="Wien",
            country="AT"
        )
        
        assert result.tax_rate == Decimal("0.0500")
        assert result.tax_amount == Decimal("5.00")
        assert result.base_amount == Decimal("100.00")
    
    def test_breakfast_deduction(self, db_session, at_tenant):
        """Test breakfast amount is deducted from base."""
        calc = CityTaxCalculator(db_session, at_tenant)
        result = calc.calculate(
            gross_amount=Decimal("110.00"),
            service_date=date(2026, 7, 1),
            city="Wien",
            country="AT",
            has_breakfast=True,
            breakfast_amount=Decimal("10.00")
        )
        
        assert result.base_amount == Decimal("100.00")
        assert result.tax_rate == Decimal("0.0500")
        assert result.tax_amount == Decimal("5.00")
    
    def test_no_breakfast(self, db_session, at_tenant):
        """Test without breakfast."""
        calc = CityTaxCalculator(db_session, at_tenant)
        result = calc.calculate(
            gross_amount=Decimal("110.00"),
            service_date=date(2026, 7, 1),
            city="Wien",
            country="AT",
            has_breakfast=False
        )
        
        assert result.base_amount == Decimal("110.00")
        assert result.tax_amount == Decimal("5.50")
    
    def test_rate_transition(self, db_session, at_tenant):
        """Test rate transition at June/July 2026."""
        calc = CityTaxCalculator(db_session, at_tenant)
        
        # Before transition
        result_june = calc.calculate(
            gross_amount=Decimal("100.00"),
            service_date=date(2026, 6, 30),
            city="Wien",
            country="AT"
        )
        assert result_june.tax_rate == Decimal("0.0320")
        
        # After transition
        result_july = calc.calculate(
            gross_amount=Decimal("100.00"),
            service_date=date(2026, 7, 1),
            city="Wien",
            country="AT"
        )
        assert result_july.tax_rate == Decimal("0.0500")
    
    def test_get_rate_info(self, db_session, at_tenant):
        """Test getting rate info."""
        calc = CityTaxCalculator(db_session, at_tenant)
        info = calc.get_rate_info("Wien", "AT", date(2026, 7, 1))
        
        assert info is not None
        assert info["rate"] == "0.0500"
        assert info["city"] == "Wien"
