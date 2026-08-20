"""
Seed data for initial setup.
Run: docker compose exec backend python -m app.scripts.seed_data
"""

from datetime import date
from sqlalchemy.orm import Session
from app.db.base import SessionLocal
from app.db.models import (
    Tenant, TaxRate, CityTaxRate, BmdAccountMapping, 
    CompanyProfile, Role, User, NumberSeries
)
from app.core.config import settings
import bcrypt

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode(), salt).decode()


def seed_tenants(db: Session):
    """Create default tenants."""
    tenants = [
        Tenant(
            name="The Hosting Club GmbH",
            country="AT",
            regime="AT_DOMESTIC",
            uid_number="ATU12345678",  # NEEDS VERIFICATION
            ico="FN123456a",  # NEEDS VERIFICATION
            is_kleinunternehmer=False,
            kleinunternehmer_limit=55000,
            kleinunternehmer_tolerance=60500,
            active=True
        ),
        Tenant(
            name="The Hosting Club s.r.o.",
            country="SK",
            regime="SK_DOMESTIC",
            uid_number="SK1234567890",  # NEEDS VERIFICATION
            ico="12345678",  # NEEDS VERIFICATION
            dic="1234567890",  # NEEDS VERIFICATION
            is_kleinunternehmer=False,
            active=True
        ),
    ]
    
    for tenant in tenants:
        existing = db.query(Tenant).filter(Tenant.name == tenant.name).first()
        if not existing:
            db.add(tenant)
            print(f"Created tenant: {tenant.name}")
        else:
            print(f"Tenant already exists: {tenant.name}")
    
    db.commit()


def seed_tax_rates(db: Session):
    """Create tax rates for AT and SK."""
    # Get tenants
    at_tenant = db.query(Tenant).filter(Tenant.country == "AT").first()
    sk_tenant = db.query(Tenant).filter(Tenant.country == "SK").first()
    
    if not at_tenant or not sk_tenant:
        print("Tenants not found, skipping tax rates")
        return
    
    tax_rates = [
        # AT Standard rates
        TaxRate(
            tenant_id=at_tenant.id, code="AT_20", name="Standard 20%",
            rate=0.2000, valid_from=date(2021, 1, 1),
            legal_reference="§ 10 Abs. 1 UStG 1994"
        ),
        TaxRate(
            tenant_id=at_tenant.id, code="AT_13", name="Ermäßigt 13%",
            rate=0.1300, valid_from=date(2021, 1, 1),
            legal_reference="§ 10 Abs. 2 UStG 1994"
        ),
        TaxRate(
            tenant_id=at_tenant.id, code="AT_10", name="Beherbergung 10%",
            rate=0.1000, valid_from=date(2021, 1, 1),
            legal_reference="§ 10 Abs. 2 Z 4 UStG 1994"
        ),
        TaxRate(
            tenant_id=at_tenant.id, code="AT_0", name="Steuerfrei 0%",
            rate=0.0000, valid_from=date(2021, 1, 1),
            legal_reference="§ 6 UStG 1994"
        ),
        TaxRate(
            tenant_id=at_tenant.id, code="AT_KLEINUNTERNEHMER", name="Kleinunternehmer",
            rate=0.0000, valid_from=date(2021, 1, 1),
            legal_reference="§ 6 Abs. 1 Z 27 UStG 1994",
            is_kleinunternehmer=True
        ),
        TaxRate(
            tenant_id=at_tenant.id, code="REVERSE_CHARGE_EU", name="Reverse Charge EU",
            rate=0.0000, valid_from=date(2021, 1, 1),
            legal_reference="§ 19 Abs. 1 UStG 1994"
        ),
        TaxRate(
            tenant_id=at_tenant.id, code="IG_LIEFERUNG", name="Innergemeinschaftliche Lieferung",
            rate=0.0000, valid_from=date(2021, 1, 1),
            legal_reference="§ 6 Abs. 1 Z 4 UStG 1994"
        ),
        TaxRate(
            tenant_id=at_tenant.id, code="DRITTLAND", name="Drittland steuerfrei",
            rate=0.0000, valid_from=date(2021, 1, 1),
            legal_reference="§ 6 Abs. 1 Z 1 UStG 1994"
        ),
        
        # SK Standard rates
        TaxRate(
            tenant_id=sk_tenant.id, code="SK_20", name="Standard 20%",
            rate=0.2000, valid_from=date(2021, 1, 1),
            legal_reference="Zákon o DPH § 27"
        ),
        TaxRate(
            tenant_id=sk_tenant.id, code="SK_10", name="Znížená 10%",
            rate=0.1000, valid_from=date(2021, 1, 1),
            legal_reference="Zákon o DPH § 27"
        ),
        TaxRate(
            tenant_id=sk_tenant.id, code="SK_0", name="Oslobodená 0%",
            rate=0.0000, valid_from=date(2021, 1, 1),
            legal_reference="Zákon o DPH § 28-42"
        ),
    ]
    
    for rate in tax_rates:
        existing = db.query(TaxRate).filter(
            TaxRate.tenant_id == rate.tenant_id,
            TaxRate.code == rate.code,
            TaxRate.valid_from == rate.valid_from
        ).first()
        if not existing:
            db.add(rate)
            print(f"Created tax rate: {rate.code}")
        else:
            print(f"Tax rate already exists: {rate.code}")
    
    db.commit()


def seed_city_tax_rates(db: Session):
    """Create city tax rates for Wien."""
    rates = [
        CityTaxRate(
            city="Wien", country="AT", rate=0.0320,
            valid_from=date(2024, 1, 1), valid_until=date(2026, 6, 30),
            notes="3.2% bis 30.06.2026"
        ),
        CityTaxRate(
            city="Wien", country="AT", rate=0.0500,
            valid_from=date(2026, 7, 1),
            notes="5% ab 01.07.2026"
        ),
    ]
    
    for rate in rates:
        existing = db.query(CityTaxRate).filter(
            CityTaxRate.city == rate.city,
            CityTaxRate.country == rate.country,
            CityTaxRate.valid_from == rate.valid_from
        ).first()
        if not existing:
            db.add(rate)
            print(f"Created city tax rate: {rate.city} {rate.rate*100}% from {rate.valid_from}")
        else:
            print(f"City tax rate already exists: {rate.city} from {rate.valid_from}")
    
    db.commit()


def seed_bmd_account_mapping(db: Session):
    """Create BMD account mapping template."""
    at_tenant = db.query(Tenant).filter(Tenant.country == "AT").first()
    
    if not at_tenant:
        print("AT tenant not found, skipping BMD mapping")
        return
    
    mappings = [
        BmdAccountMapping(
            tenant_id=at_tenant.id, service_type="accommodation",
            konto="4000", gkonto="2000", steuercode="2",
            valid_from=date(2024, 1, 1)
        ),
        BmdAccountMapping(
            tenant_id=at_tenant.id, service_type="cleaning",
            konto="4010", gkonto="2000", steuercode="2",
            valid_from=date(2024, 1, 1)
        ),
        BmdAccountMapping(
            tenant_id=at_tenant.id, service_type="parking",
            konto="4020", gkonto="2000", steuercode="2",
            valid_from=date(2024, 1, 1)
        ),
        BmdAccountMapping(
            tenant_id=at_tenant.id, service_type="breakfast",
            konto="4030", gkonto="2000", steuercode="2",
            valid_from=date(2024, 1, 1)
        ),
        BmdAccountMapping(
            tenant_id=at_tenant.id, service_type="late_checkout",
            konto="4040", gkonto="2000", steuercode="2",
            valid_from=date(2024, 1, 1)
        ),
        BmdAccountMapping(
            tenant_id=at_tenant.id, service_type="property_management",
            konto="5000", gkonto="2000", steuercode="2",
            valid_from=date(2024, 1, 1)
        ),
    ]
    
    for mapping in mappings:
        existing = db.query(BmdAccountMapping).filter(
            BmdAccountMapping.tenant_id == mapping.tenant_id,
            BmdAccountMapping.service_type == mapping.service_type,
            BmdAccountMapping.valid_from == mapping.valid_from
        ).first()
        if not existing:
            db.add(mapping)
            print(f"Created BMD mapping: {mapping.service_type}")
        else:
            print(f"BMD mapping already exists: {mapping.service_type}")
    
    db.commit()


def seed_roles(db: Session):
    """Create default roles."""
    roles = [
        Role(name="admin", description="Full access"),
        Role(name="accountant", description="Invoice management, reports"),
        Role(name="viewer", description="Read-only access"),
    ]
    
    for role in roles:
        existing = db.query(Role).filter(Role.name == role.name).first()
        if not existing:
            db.add(role)
            print(f"Created role: {role.name}")
        else:
            print(f"Role already exists: {role.name}")
    
    db.commit()


def seed_admin_user(db: Session):
    """Create admin user."""
    existing = db.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
    if existing:
        print(f"Admin user already exists: {settings.ADMIN_EMAIL}")
        return
    
    admin_role = db.query(Role).filter(Role.name == "admin").first()
    at_tenant = db.query(Tenant).filter(Tenant.country == "AT").first()
    
    user = User(
        email=settings.ADMIN_EMAIL,
        hashed_password=hash_password(settings.ADMIN_PASSWORD),
        full_name="Admin",
        is_active=True,
        is_superuser=True,
        tenant_id=at_tenant.id if at_tenant else None
    )
    db.add(user)
    db.flush()
    
    if admin_role:
        from app.db.models import UserRole
        user_role = UserRole(user_id=user.id, role_id=admin_role.id)
        db.add(user_role)
    
    db.commit()
    print(f"Created admin user: {settings.ADMIN_EMAIL}")


def seed_number_series(db: Session):
    """Create number series for current year."""
    at_tenant = db.query(Tenant).filter(Tenant.country == "AT").first()
    sk_tenant = db.query(Tenant).filter(Tenant.country == "SK").first()
    current_year = date.today().year
    
    series = []
    
    if at_tenant:
        series.extend([
            NumberSeries(tenant_id=at_tenant.id, series_key="GAST", year=current_year, last_value=0, prefix="GAST"),
            NumberSeries(tenant_id=at_tenant.id, series_key="PM", year=current_year, last_value=0, prefix="PM"),
        ])
    
    if sk_tenant:
        series.append(
            NumberSeries(tenant_id=sk_tenant.id, series_key="SK", year=current_year, last_value=0, prefix="SK")
        )
    
    for s in series:
        existing = db.query(NumberSeries).filter(
            NumberSeries.tenant_id == s.tenant_id,
            NumberSeries.series_key == s.series_key,
            NumberSeries.year == s.year
        ).first()
        if not existing:
            db.add(s)
            print(f"Created number series: {s.series_key}-{s.year}")
        else:
            print(f"Number series already exists: {s.series_key}-{s.year}")
    
    db.commit()


def main():
    """Run all seed functions."""
    print("Starting seed data...")
    db = SessionLocal()
    
    try:
        seed_tenants(db)
        seed_tax_rates(db)
        seed_city_tax_rates(db)
        seed_bmd_account_mapping(db)
        seed_roles(db)
        seed_admin_user(db)
        seed_number_series(db)
        print("\nSeed data completed!")
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
