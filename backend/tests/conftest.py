"""
Test fixtures for pytest.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.base import Base
from app.db.models import Tenant, TaxRate, CityTaxRate


@pytest.fixture(scope="function")
def db_session():
    """Create a test database session."""
    # Use SQLite for tests
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    yield session
    
    session.close()


@pytest.fixture
def at_tenant(db_session):
    """Create AT tenant."""
    tenant = Tenant(
        name="Test AT GmbH",
        country="AT",
        regime="AT_DOMESTIC",
        uid_number="ATU12345678",
        is_kleinunternehmer=False,
        kleinunternehmer_limit=55000,
        kleinunternehmer_tolerance=60500,
        active=True
    )
    db_session.add(tenant)
    db_session.flush()
    
    # Add tax rates
    tax_rates = [
        TaxRate(tenant_id=tenant.id, code="AT_20", name="Standard 20%", rate=0.2000, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="AT_13", name="Ermäßigt 13%", rate=0.1300, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="AT_10", name="Beherbergung 10%", rate=0.1000, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="AT_0", name="Steuerfrei 0%", rate=0.0000, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="AT_KLEINUNTERNEHMER", name="Kleinunternehmer", rate=0.0000, valid_from="2021-01-01", is_kleinunternehmer=True),
        TaxRate(tenant_id=tenant.id, code="REVERSE_CHARGE_EU", name="Reverse Charge EU", rate=0.0000, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="IG_LIEFERUNG", name="Innergemeinschaftliche Lieferung", rate=0.0000, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="DRITTLAND", name="Drittland steuerfrei", rate=0.0000, valid_from="2021-01-01"),
    ]
    for rate in tax_rates:
        db_session.add(rate)
    
    # Add city tax rates
    city_tax_rates = [
        CityTaxRate(city="Wien", country="AT", rate=0.0320, valid_from="2024-01-01", valid_until="2026-06-30", notes="3.2%"),
        CityTaxRate(city="Wien", country="AT", rate=0.0500, valid_from="2026-07-01", notes="5%"),
    ]
    for rate in city_tax_rates:
        db_session.add(rate)
    
    db_session.commit()
    
    return tenant


@pytest.fixture
def sk_tenant(db_session):
    """Create SK tenant."""
    tenant = Tenant(
        name="Test SK s.r.o.",
        country="SK",
        regime="SK_DOMESTIC",
        uid_number="SK1234567890",
        is_kleinunternehmer=False,
        active=True
    )
    db_session.add(tenant)
    db_session.flush()
    
    # Add tax rates
    tax_rates = [
        TaxRate(tenant_id=tenant.id, code="SK_20", name="Standard 20%", rate=0.2000, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="SK_10", name="Znížená 10%", rate=0.1000, valid_from="2021-01-01"),
        TaxRate(tenant_id=tenant.id, code="SK_0", name="Oslobodená 0%", rate=0.0000, valid_from="2021-01-01"),
    ]
    for rate in tax_rates:
        db_session.add(rate)
    
    db_session.commit()
    
    return tenant
