"""Seed companies from guest portal LOL CSV."""

from datetime import date
from sqlalchemy.orm import Session
from app.db.base import SessionLocal
from app.db.models import Tenant, CompanyProfile, NumberSeries, TaxRate, CityTaxRate
import bcrypt


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode(), salt).decode()


COMPANIES = [
    {"name": "ALDULFI Immo GmbH", "vat_id": "ATU82412569", "country": "AT", "series_prefix": "ALDULFI"},
    {"name": "Al-Tikriety Immobilien GmbH", "vat_id": "ATU75763648", "country": "AT", "series_prefix": "ATIK"},
    {"name": "SAAB Real Estate s.r.o.", "vat_id": "SK2122104490", "country": "SK", "series_prefix": "SAAB"},
    {"name": "PSHM Immobilien GmbH", "vat_id": "ATU75761436", "country": "AT", "series_prefix": "PSHM"},
    {"name": "HSM Immobilien OG", "vat_id": "ATU78148559", "country": "AT", "series_prefix": "HSM"},
    {"name": "Saad Rashid Noaman", "vat_id": "ATU69762928", "country": "AT", "series_prefix": "NOAMAN"},
    {"name": "Karin Neubauer", "vat_id": "ATU71304956", "country": "AT", "series_prefix": "NEUBAUER"},
    {"name": "Leutgeb Holding GmbH", "vat_id": "ATU73967718", "country": "AT", "series_prefix": "LEUTGEB"},
    {"name": "Mesar Immobilien GmbH", "vat_id": "ATU78090049", "country": "AT", "series_prefix": "MESAR"},
    {"name": "Sared Immobilien GmbH", "vat_id": "ATU80513678", "country": "AT", "series_prefix": "SARED"},
    {"name": "Sami Ali Alhassan", "vat_id": "ATU76876007", "country": "AT", "series_prefix": "ALHASSAN"},
    {"name": "Usama Jasem", "vat_id": "ATU80281419", "country": "AT", "series_prefix": "JASEM"},
    {"name": "Ahmed Dalla", "vat_id": "ATU82412569", "country": "AT", "series_prefix": "DALLA"},
    {"name": "C.D Alpengold GmbH", "vat_id": "ATU82412569", "country": "AT", "series_prefix": "ALPENGOLD"},
    {"name": "Raghad Al Shatei", "vat_id": "ATU82412569", "country": "AT", "series_prefix": "SHATEI"},
    {"name": "Suha Khalid", "vat_id": "ATU82412569", "country": "AT", "series_prefix": "SUHA"},
]


def seed_companies(db: Session):
    current_year = date.today().year
    
    for company in COMPANIES:
        existing = db.query(Tenant).filter(Tenant.name == company["name"]).first()
        if existing:
            print(f"  Already exists: {company['name']}")
            continue
        
        tenant = Tenant(
            name=company["name"],
            country=company["country"],
            regime=company["country"] + "_DOMESTIC",
            uid_number=company["vat_id"],
            is_kleinunternehmer=False,
            active=True
        )
        db.add(tenant)
        db.flush()
        
        profile = CompanyProfile(
            tenant_id=tenant.id,
            name=company["name"],
            country=company["country"],
            uid_number=company["vat_id"],
            default_series_prefix=company["series_prefix"]
        )
        db.add(profile)
        
        series = NumberSeries(
            tenant_id=tenant.id,
            series_key=company["series_prefix"],
            year=current_year,
            last_value=0,
            prefix=company["series_prefix"],
            format_pattern="{PREFIX}-{YYYY}-{SEQ:04d}"
        )
        db.add(series)
        
        guest_series = NumberSeries(
            tenant_id=tenant.id,
            series_key=company["series_prefix"] + "-GAST",
            year=current_year,
            last_value=0,
            prefix=company["series_prefix"] + "-GAST",
            format_pattern="{PREFIX}-{YYYY}-{SEQ:04d}"
        )
        db.add(guest_series)
        
        print(f"  Created: {company['name']} ({company['vat_id']}) - {company['series_prefix']}")
    
    db.commit()


def seed_freelancer(db: Session):
    existing = db.query(Tenant).filter(Tenant.name == "The Hosting Club - Freelancer").first()
    if existing:
        print("  Freelancer already exists")
        return
    
    tenant = Tenant(
        name="The Hosting Club - Freelancer",
        country="AT",
        regime="AT_DOMESTIC",
        uid_number="",
        is_kleinunternehmer=False,
        active=True
    )
    db.add(tenant)
    db.flush()
    
    profile = CompanyProfile(
        tenant_id=tenant.id,
        name="The Hosting Club - Freelancer",
        country="AT",
        default_series_prefix="FREELANCER"
    )
    db.add(profile)
    
    current_year = date.today().year
    series = NumberSeries(
        tenant_id=tenant.id,
        series_key="FREELANCER",
        year=current_year,
        last_value=0,
        prefix="FREELANCER",
        format_pattern="{PREFIX}-{YYYY}-{SEQ:04d}"
    )
    db.add(series)
    db.commit()
    print("  Created: Freelancer tenant")


def seed_tax_rates(db: Session):
    tenants = db.query(Tenant).filter(Tenant.active == True).all()
    
    for tenant in tenants:
        existing = db.query(TaxRate).filter(TaxRate.tenant_id == tenant.id).first()
        if existing:
            continue
        
        if tenant.country == "AT":
            rates = [
                TaxRate(tenant_id=tenant.id, code="AT_20", name="Standard 20%", rate=0.2000, valid_from=date(2021, 1, 1)),
                TaxRate(tenant_id=tenant.id, code="AT_10", name="Beherbergung 10%", rate=0.1000, valid_from=date(2021, 1, 1)),
                TaxRate(tenant_id=tenant.id, code="AT_13", name="Ermäßigt 13%", rate=0.1300, valid_from=date(2021, 1, 1)),
                TaxRate(tenant_id=tenant.id, code="AT_0", name="Steuerfrei 0%", rate=0.0000, valid_from=date(2021, 1, 1)),
            ]
        elif tenant.country == "SK":
            rates = [
                TaxRate(tenant_id=tenant.id, code="SK_20", name="Standard 20%", rate=0.2000, valid_from=date(2021, 1, 1)),
                TaxRate(tenant_id=tenant.id, code="SK_10", name="Znížená 10%", rate=0.1000, valid_from=date(2021, 1, 1)),
                TaxRate(tenant_id=tenant.id, code="SK_0", name="Oslobodená 0%", rate=0.0000, valid_from=date(2021, 1, 1)),
            ]
        else:
            rates = []
        
        for rate in rates:
            db.add(rate)
    
    db.commit()
    print("  Tax rates created")


def seed_city_tax(db: Session):
    existing = db.query(CityTaxRate).first()
    if existing:
        print("  City tax rates exist")
        return
    
    rates = [
        CityTaxRate(city="Wien", country="AT", rate=0.0320, valid_from=date(2024, 1, 1), valid_until=date(2026, 6, 30), notes="3.2%"),
        CityTaxRate(city="Wien", country="AT", rate=0.0500, valid_from=date(2026, 7, 1), notes="5% ab 01.07.2026"),
    ]
    for rate in rates:
        db.add(rate)
    db.commit()
    print("  City tax rates created")


def main():
    print("Seeding companies...")
    db = SessionLocal()
    try:
        seed_companies(db)
        seed_freelancer(db)
        seed_tax_rates(db)
        seed_city_tax(db)
        print("Done!")
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
