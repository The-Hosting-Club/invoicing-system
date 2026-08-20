"""
City Tax Calculator Engine.
Handles Wien Ortstaxe calculation.

TAX-REVIEW: City tax rates and rules must be verified.
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.db.models import CityTaxRate, Tenant


class CityTaxResult:
    """Result of city tax calculation."""
    
    def __init__(
        self,
        base_amount: Decimal,
        tax_rate: Decimal,
        tax_amount: Decimal,
        city: str,
        country: str,
        valid_from: date,
        valid_until: Optional[date] = None,
        notes: Optional[str] = None
    ):
        self.base_amount = base_amount
        self.tax_rate = tax_rate
        self.tax_amount = tax_amount
        self.city = city
        self.country = country
        self.valid_from = valid_from
        self.valid_until = valid_until
        self.notes = notes
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "base_amount": str(self.base_amount),
            "tax_rate": str(self.tax_rate),
            "tax_amount": str(self.tax_amount),
            "city": self.city,
            "country": self.country,
            "valid_from": str(self.valid_from),
            "valid_until": str(self.valid_until) if self.valid_until else None,
            "notes": self.notes,
        }


class CityTaxCalculator:
    """
    City tax calculation engine.
    
    TAX-REVIEW: Verify city tax rates and calculation rules.
    """
    
    def __init__(self, db: Session, tenant: Tenant):
        self.db = db
        self.tenant = tenant
    
    def calculate(
        self,
        gross_amount: Decimal,
        service_date: date,
        city: str = "Wien",
        country: str = "AT",
        has_breakfast: bool = False,
        breakfast_amount: Decimal = Decimal("0")
    ) -> CityTaxResult:
        """
        Calculate city tax for accommodation.
        
        Args:
            gross_amount: Gross accommodation amount (including tax)
            service_date: Date of service (for rate lookup)
            city: City name
            country: Country code
            has_breakfast: Whether breakfast is included
            breakfast_amount: Breakfast amount (excluded from base)
        
        Returns:
            CityTaxResult with calculation details
        
        TAX-REVIEW: Verify calculation base and breakfast deduction.
        """
        # Get city tax rate
        rate_obj = self._get_city_tax_rate(city, country, service_date)
        
        if not rate_obj:
            raise ValueError(f"City tax rate not found for {city}, {country} on {service_date}")
        
        rate = Decimal(str(rate_obj.rate))
        
        # Calculate base (gross - breakfast)
        if has_breakfast and breakfast_amount > 0:
            base_amount = gross_amount - breakfast_amount
        else:
            base_amount = gross_amount
        
        # For VAT-inclusive amounts, we need to extract the VAT-free base
        # TAX-REVIEW: Verify this calculation method
        # If 5% city tax, then 4.7619% of gross = city tax base
        # This is because city tax is calculated on net accommodation amount
        
        # Calculate city tax
        tax_amount = (base_amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        
        return CityTaxResult(
            base_amount=base_amount,
            tax_rate=rate,
            tax_amount=tax_amount,
            city=city,
            country=country,
            valid_from=rate_obj.valid_from,
            valid_until=rate_obj.valid_until,
            notes=rate_obj.notes
        )
    
    def calculate_from_net(
        self,
        net_amount: Decimal,
        service_date: date,
        city: str = "Wien",
        country: str = "AT",
        has_breakfast: bool = False,
        breakfast_amount: Decimal = Decimal("0")
    ) -> CityTaxResult:
        """
        Calculate city tax from net amount (excluding VAT).
        
        Args:
            net_amount: Net accommodation amount (excluding VAT)
            service_date: Date of service
            city: City name
            country: Country code
            has_breakfast: Whether breakfast is included
            breakfast_amount: Breakfast amount (excluded from base)
        
        Returns:
            CityTaxResult
        
        TAX-REVIEW: Verify if base is net or gross amount.
        """
        rate_obj = self._get_city_tax_rate(city, country, service_date)
        
        if not rate_obj:
            raise ValueError(f"City tax rate not found for {city}, {country} on {service_date}")
        
        rate = Decimal(str(rate_obj.rate))
        
        # Base is net amount minus breakfast
        if has_breakfast and breakfast_amount > 0:
            base_amount = net_amount - breakfast_amount
        else:
            base_amount = net_amount
        
        tax_amount = (base_amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        
        return CityTaxResult(
            base_amount=base_amount,
            tax_rate=rate,
            tax_amount=tax_amount,
            city=city,
            country=country,
            valid_from=rate_obj.valid_from,
            valid_until=rate_obj.valid_until,
            notes=rate_obj.notes
        )
    
    def _get_city_tax_rate(self, city: str, country: str, service_date: date) -> Optional[CityTaxRate]:
        """Get city tax rate from database."""
        return self.db.query(CityTaxRate).filter(
            CityTaxRate.city == city,
            CityTaxRate.country == country,
            CityTaxRate.valid_from <= service_date,
            (CityTaxRate.valid_until.is_(None) | (CityTaxRate.valid_until >= service_date))
        ).first()
    
    def get_rate_info(self, city: str = "Wien", country: str = "AT", service_date: Optional[date] = None) -> Optional[Dict[str, Any]]:
        """Get current city tax rate info."""
        if service_date is None:
            service_date = date.today()
        
        rate_obj = self._get_city_tax_rate(city, country, service_date)
        
        if rate_obj:
            return {
                "city": rate_obj.city,
                "country": rate_obj.country.value if rate_obj.country else None,
                "rate": str(rate_obj.rate),
                "rate_percent": str(rate_obj.rate * 100) + "%",
                "valid_from": str(rate_obj.valid_from),
                "valid_until": str(rate_obj.valid_until) if rate_obj.valid_until else "open",
                "notes": rate_obj.notes
            }
        return None
