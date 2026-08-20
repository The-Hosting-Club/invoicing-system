"""
Tax Calculator Engine.
Version: 1.0.0
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.db.models import TaxRate, Tenant


class TaxCalculationResult:
    """Result of tax calculation."""
    
    def __init__(
        self,
        tax_code: str,
        tax_rate: Decimal,
        net_amount: Decimal,
        tax_amount: Decimal,
        gross_amount: Decimal,
        legal_reference: Optional[str] = None,
        exempt_reason: Optional[str] = None,
        regime: str = "AT_DOMESTIC"
    ):
        self.tax_code = tax_code
        self.tax_rate = tax_rate
        self.net_amount = net_amount
        self.tax_amount = tax_amount
        self.gross_amount = gross_amount
        self.legal_reference = legal_reference
        self.exempt_reason = exempt_reason
        self.regime = regime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "tax_code": self.tax_code,
            "tax_rate": str(self.tax_rate),
            "net_amount": str(self.net_amount),
            "tax_amount": str(self.tax_amount),
            "gross_amount": str(self.gross_amount),
            "legal_reference": self.legal_reference,
            "exempt_reason": self.exempt_reason,
            "regime": self.regime,
        }


class TaxCalculator:
    """
    Tax calculation engine.
    
    TAX-REVIEW: All tax rates and rules must be verified by tax advisor.
    """
    
    def __init__(self, db: Session, tenant: Tenant):
        self.db = db
        self.tenant = tenant
    
    def calculate(
        self,
        net_amount: Decimal,
        tax_code: str,
        calculation_date: Optional[date] = None
    ) -> TaxCalculationResult:
        """
        Calculate tax for a given net amount and tax code.
        
        Args:
            net_amount: Net amount before tax
            tax_code: Tax code (e.g., AT_20, AT_10, SK_20)
            calculation_date: Date for tax rate lookup (default: today)
        
        Returns:
            TaxCalculationResult with all amounts and metadata
        
        TAX-REVIEW: Verify tax codes and rates with tax advisor.
        """
        if calculation_date is None:
            calculation_date = date.today()
        
        # Get tax rate from database
        tax_rate_obj = self._get_tax_rate(tax_code, calculation_date)
        
        if not tax_rate_obj:
            raise ValueError(f"Tax rate not found for code {tax_code} on {calculation_date}")
        
        # Calculate
        rate = Decimal(str(tax_rate_obj.rate))
        tax_amount = (net_amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        gross_amount = net_amount + tax_amount
        
        # Determine regime
        regime = self._determine_regime(tax_code)
        
        return TaxCalculationResult(
            tax_code=tax_code,
            tax_rate=rate,
            net_amount=net_amount,
            tax_amount=tax_amount,
            gross_amount=gross_amount,
            legal_reference=tax_rate_obj.legal_reference,
            exempt_reason=self._get_exempt_reason(tax_code),
            regime=regime
        )
    
    def calculate_from_gross(
        self,
        gross_amount: Decimal,
        tax_code: str,
        calculation_date: Optional[date] = None
    ) -> TaxCalculationResult:
        """
        Calculate net and tax from gross amount.
        
        Args:
            gross_amount: Gross amount including tax
            tax_code: Tax code
            calculation_date: Date for tax rate lookup
        
        Returns:
            TaxCalculationResult
        
        TAX-REVIEW: Verify reverse calculation logic.
        """
        if calculation_date is None:
            calculation_date = date.today()
        
        tax_rate_obj = self._get_tax_rate(tax_code, calculation_date)
        
        if not tax_rate_obj:
            raise ValueError(f"Tax rate not found for code {tax_code} on {calculation_date}")
        
        rate = Decimal(str(tax_rate_obj.rate))
        
        if rate == 0:
            return TaxCalculationResult(
                tax_code=tax_code,
                tax_rate=Decimal("0"),
                net_amount=gross_amount,
                tax_amount=Decimal("0"),
                gross_amount=gross_amount,
                legal_reference=tax_rate_obj.legal_reference,
                exempt_reason=self._get_exempt_reason(tax_code),
                regime=self._determine_regime(tax_code)
            )
        
        # net = gross / (1 + rate)
        net_amount = (gross_amount / (1 + rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tax_amount = gross_amount - net_amount
        
        return TaxCalculationResult(
            tax_code=tax_code,
            tax_rate=rate,
            net_amount=net_amount,
            tax_amount=tax_amount,
            gross_amount=gross_amount,
            legal_reference=tax_rate_obj.legal_reference,
            exempt_reason=self._get_exempt_reason(tax_code),
            regime=self._determine_regime(tax_code)
        )
    
    def _get_tax_rate(self, tax_code: str, calculation_date: date) -> Optional[TaxRate]:
        """Get tax rate from database."""
        return self.db.query(TaxRate).filter(
            TaxRate.tenant_id == self.tenant.id,
            TaxRate.code == tax_code,
            TaxRate.valid_from <= calculation_date,
            (TaxRate.valid_until.is_(None) | (TaxRate.valid_until >= calculation_date)),
            TaxRate.active == True
        ).first()
    
    def _determine_regime(self, tax_code: str) -> str:
        """Determine tax regime from code."""
        if tax_code.startswith("AT_"):
            return "AT_DOMESTIC"
        elif tax_code.startswith("SK_"):
            return "SK_DOMESTIC"
        elif tax_code == "REVERSE_CHARGE_EU":
            return "REVERSE_CHARGE_EU"
        elif tax_code == "IG_LIEFERUNG":
            return "IG_LIEFERUNG"
        elif tax_code == "DRITTLAND":
            return "DRITTLAND"
        elif tax_code == "AT_KLEINUNTERNEHMER":
            return "AT_KLEINUNTERNEHMER"
        else:
            return "UNKNOWN"
    
    def _get_exempt_reason(self, tax_code: str) -> Optional[str]:
        """Get exempt reason for tax code."""
        # TAX-REVIEW: Verify exempt reasons with tax advisor
        exempt_reasons = {
            "AT_0": "Steuerfrei gemäß § 6 UStG 1994",
            "AT_KLEINUNTERNEHMER": "Kein Umsatzsteuerausweis aufgrund Anwendung der Kleinunternehmerregelung gemäß § 6 Abs. 1 Z 27 UStG.",
            "REVERSE_CHARGE_EU": "Steuerschuldnerschaft des Leistungsempfängers (Reverse Charge) gemäß § 19 Abs. 1 UStG 1994.",
            "IG_LIEFERUNG": "Steuerfreie innergemeinschaftliche Lieferung gemäß § 6 Abs. 1 Z 4 UStG 1994.",
            "DRITTLAND": "Steuerfreie Ausfuhrlieferung gemäß § 6 Abs. 1 Z 1 UStG 1994.",
        }
        return exempt_reasons.get(tax_code)
    
    def get_valid_tax_codes(self, calculation_date: Optional[date] = None) -> list:
        """Get list of valid tax codes for tenant."""
        if calculation_date is None:
            calculation_date = date.today()
        
        rates = self.db.query(TaxRate).filter(
            TaxRate.tenant_id == self.tenant.id,
            TaxRate.valid_from <= calculation_date,
            (TaxRate.valid_until.is_(None) | (TaxRate.valid_until >= calculation_date)),
            TaxRate.active == True
        ).all()
        
        return [r.code for r in rates]
