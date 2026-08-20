"""
Database models for Invoicing System.
"""

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date, Text, Numeric,
    ForeignKey, UniqueConstraint, CheckConstraint, Index, Enum as SQLEnum
)
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.base import Base


# ── Enums ──

class CountryCode(enum.Enum):
    AT = "AT"
    SK = "SK"
    DE = "DE"
    EU = "EU"
    OTHER = "OTHER"


class InvoiceStatus(enum.Enum):
    DRAFT = "draft"
    READY_FOR_REVIEW = "ready_for_review"
    APPROVED = "approved"
    ISSUED = "issued"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    CREDITED = "credited"


class PaymentMethod(enum.Enum):
    BANK_TRANSFER = "bank_transfer"
    CREDIT_CARD = "credit_card"
    PAYPAL = "paypal"
    CASH = "cash"  # Reference to external RKSV register only
    OTHER = "other"


class DocumentType(enum.Enum):
    INVOICE = "invoice"
    CREDIT_NOTE = "credit_note"
    CORRECTION = "correction"
    RECEIPT = "receipt"


class RetentionClass(enum.Enum):
    STANDARD_7Y = "standard_7y"  # AT: 7 years
    PROPERTY_22Y = "property_22y"  # AT: 22 years (real estate)
    SK_10Y = "sk_10y"  # SK: 10 years


# ── Tenants & Organizations ──

class Tenant(Base):
    __tablename__ = "tenants"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    country = Column(SQLEnum(CountryCode), nullable=False)
    regime = Column(String(50), nullable=False)  # AT_DOMESTIC, SK_DOMESTIC, etc.
    uid_number = Column(String(50))  # ATUxxxxxxxx or SK IČ DPH
    ico = Column(String(50))  # IČO
    dic = Column(String(50))  # DIČ
    is_kleinunternehmer = Column(Boolean, default=False)
    kleinunternehmer_limit = Column(Numeric(10, 2), default=55000)
    kleinunternehmer_tolerance = Column(Numeric(10, 2), default=60500)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    company_profiles = relationship("CompanyProfile", back_populates="tenant")
    invoices = relationship("Invoice", back_populates="tenant")


class CompanyProfile(Base):
    __tablename__ = "company_profiles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    name = Column(String(255), nullable=False)
    legal_form = Column(String(100))  # GmbH, s.r.o., etc.
    address = Column(Text)
    city = Column(String(100))
    postcode = Column(String(20))
    country = Column(SQLEnum(CountryCode), nullable=False)
    uid_number = Column(String(50))
    iban = Column(String(50))
    bic = Column(String(20))
    bank_name = Column(String(255))
    logo_url = Column(String(500))
    peppol_id = Column(String(100))
    email = Column(String(255))
    phone = Column(String(50))
    website = Column(String(255))
    
    # Number series defaults
    default_series_prefix = Column(String(20))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="company_profiles")


# ── Users & Auth ──

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    roles = relationship("UserRole", back_populates="user")


class Role(Base):
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    
    # Relationships
    permissions = relationship("RolePermission", back_populates="role")


class UserRole(Base):
    __tablename__ = "user_roles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="roles")
    role = relationship("Role")


class RolePermission(Base):
    __tablename__ = "role_permissions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    permission = Column(String(100), nullable=False)  # e.g., "invoices.create", "invoices.approve"
    
    # Relationships
    role = relationship("Role", back_populates="permissions")


# ── Customers ──

class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # Type
    is_company = Column(Boolean, default=False)
    
    # Name
    first_name = Column(String(100))
    last_name = Column(String(100))
    company_name = Column(String(255))
    
    # Contact
    email = Column(String(255))
    phone = Column(String(50))
    
    # Address
    address = Column(Text)
    city = Column(String(100))
    postcode = Column(String(20))
    country = Column(SQLEnum(CountryCode), nullable=False)
    
    # Tax
    uid_number = Column(String(50))
    tax_number = Column(String(50))
    
    # Payment
    payment_terms_days = Column(Integer, default=14)
    
    # Preferences
    language = Column(String(5), default="de")  # de, en
    
    # Peppol
    peppol_id = Column(String(100))
    
    # Notes
    notes = Column(Text)
    
    # KrossBooking
    kross_guest_id = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    invoices = relationship("Invoice", back_populates="customer")


# ── Properties & Units ──

class Property(Base):
    __tablename__ = "properties"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    code = Column(String(50), nullable=False)  # e.g., ST921
    name = Column(String(255), nullable=False)
    address = Column(Text)
    city = Column(String(100))
    postcode = Column(String(20))
    country = Column(SQLEnum(CountryCode))
    
    # Owner
    owner_id = Column(Integer, ForeignKey("owners.id"))
    
    # Cost center
    cost_center_id = Column(Integer, ForeignKey("cost_centers.id"))
    
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    owner = relationship("Owner", back_populates="properties")
    units = relationship("Unit", back_populates="property")
    cost_center = relationship("CostCenter", back_populates="properties")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_property_tenant_code"),
    )


class Unit(Base):
    __tablename__ = "units"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=False)
    name = Column(String(255), nullable=False)  # e.g., Apartment 1
    code = Column(String(50))  # e.g., LG01
    
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    property = relationship("Property", back_populates="units")


class CostCenter(Base):
    __tablename__ = "cost_centers"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    code = Column(String(50), nullable=False)
    name = Column(String(255))
    description = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    properties = relationship("Property", back_populates="cost_center")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_cost_center_tenant_code"),
    )


class Owner(Base):
    __tablename__ = "owners"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    name = Column(String(255), nullable=False)
    company_name = Column(String(255))
    email = Column(String(255))
    phone = Column(String(50))
    address = Column(Text)
    city = Column(String(100))
    postcode = Column(String(20))
    country = Column(SQLEnum(CountryCode))
    uid_number = Column(String(50))
    iban = Column(String(50))
    bic = Column(String(20))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    properties = relationship("Property", back_populates="owner")


# ── Reservations (from KrossBooking) ──

class Reservation(Base):
    __tablename__ = "reservations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # KrossBooking IDs
    kross_id = Column(String(100), nullable=False)
    kross_cod = Column(String(100))
    
    # Property/Unit
    property_id = Column(Integer, ForeignKey("properties.id"))
    unit_id = Column(Integer, ForeignKey("units.id"))
    
    # Guest
    customer_id = Column(Integer, ForeignKey("customers.id"))
    guest_name = Column(String(255))
    guest_email = Column(String(255))
    guest_phone = Column(String(50))
    guest_count = Column(Integer, default=1)
    
    # Dates
    check_in = Column(Date, nullable=False)
    check_out = Column(Date, nullable=False)
    nights = Column(Integer)
    
    # Channel
    channel = Column(String(50))  # airbnb, booking, direct
    
    # Status
    status = Column(String(50))
    
    # Billing
    total_amount = Column(Numeric(10, 2))
    currency = Column(String(3), default="EUR")
    
    # City tax
    city_tax_base = Column(Numeric(10, 2))
    city_tax_amount = Column(Numeric(10, 2))
    city_tax_rate = Column(Numeric(5, 4))
    city_tax_relevant = Column(Boolean, default=True)
    
    # Breakfast (not subject to city tax)
    breakfast_amount = Column(Numeric(10, 2), default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    property_ref = relationship("Property")
    unit = relationship("Unit")
    customer = relationship("Customer")
    invoices = relationship("Invoice", back_populates="reservation")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "kross_id", name="uq_reservation_tenant_kross"),
    )


# ── Tax Rates ──

class TaxRate(Base):
    __tablename__ = "tax_rates"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    code = Column(String(50), nullable=False)  # AT_20, AT_10, SK_20, etc.
    name = Column(String(100))
    rate = Column(Numeric(5, 4), nullable=False)  # 0.2000 for 20%
    description = Column(Text)
    
    # Validity
    valid_from = Column(Date, nullable=False)
    valid_until = Column(Date)  # NULL = still valid
    
    # Legal reference
    legal_reference = Column(Text)
    
    # Is this rate for Kleinunternehmer?
    is_kleinunternehmer = Column(Boolean, default=False)
    
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    invoice_lines = relationship("InvoiceLine", back_populates="tax_rate")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", "valid_from", name="uq_tax_rate_tenant_code_from"),
    )


class CityTaxRate(Base):
    __tablename__ = "city_tax_rates"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    city = Column(String(100), nullable=False)  # Wien
    country = Column(SQLEnum(CountryCode), nullable=False)
    rate = Column(Numeric(5, 4), nullable=False)  # 0.0320 for 3.2%
    
    # Validity
    valid_from = Column(Date, nullable=False)
    valid_until = Column(Date)  # NULL = still valid
    
    # Notes
    notes = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("city", "country", "valid_from", name="uq_city_tax_rate_city_country_from"),
    )


# ── Number Series ──

class NumberSeries(Base):
    __tablename__ = "number_series"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    series_key = Column(String(50), nullable=False)  # GAST, PM, SK, etc.
    year = Column(Integer, nullable=False)
    last_value = Column(Integer, nullable=False, default=0)
    
    # Format
    prefix = Column(String(20))
    format_pattern = Column(String(50), default="{PREFIX}-{YYYY}-{SEQ:04d}")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "series_key", "year", name="uq_number_series_tenant_key_year"),
    )


# ── Invoices ──

class Invoice(Base):
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"))
    reservation_id = Column(Integer, ForeignKey("reservations.id"))
    
    # Invoice number
    invoice_number = Column(String(50))
    series_key = Column(String(50))
    
    # Status
    status = Column(SQLEnum(InvoiceStatus), nullable=False, default=InvoiceStatus.DRAFT)
    
    # Dates
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date)
    service_period_from = Column(Date)
    service_period_to = Column(Date)
    
    # Amounts
    subtotal = Column(Numeric(10, 2), nullable=False, default=0)  # Sum of line net amounts
    tax_amount = Column(Numeric(10, 2), nullable=False, default=0)  # Sum of line tax amounts
    total = Column(Numeric(10, 2), nullable=False, default=0)  # subtotal + tax_amount
    
    # City tax (separate from USt base)
    city_tax_amount = Column(Numeric(10, 2), default=0)
    
    # Currency
    currency = Column(String(3), default="EUR")
    
    # Tax regime
    regime = Column(String(50))  # AT_DOMESTIC, SK_DOMESTIC, REVERSE_CHARGE_EU, etc.
    tax_code = Column(String(50))
    
    # Kleinbetragsrechnung (<= 400 EUR)
    is_kleinbetragsrechnung = Column(Boolean, default=False)
    
    # UIDs
    issuer_uid = Column(String(50))
    recipient_uid = Column(String(50))
    
    # Legal text
    legal_notes = Column(Text)
    
    # Snapshot (immutable after issuance)
    snapshot_json = Column(Text)  # Full invoice data as JSON
    snapshot_hash = Column(String(64))  # SHA-256 of snapshot
    
    # Metadata
    notes = Column(Text)
    internal_notes = Column(Text)
    
    # Payment
    payment_method = Column(SQLEnum(PaymentMethod))
    payment_reference = Column(String(100))
    
    # Timestamps
    issued_at = Column(DateTime)
    paid_at = Column(DateTime)
    cancelled_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="invoices")
    customer = relationship("Customer", back_populates="invoices")
    reservation = relationship("Reservation", back_populates="invoices")
    lines = relationship("InvoiceLine", back_populates="invoice", order_by="InvoiceLine.sort_order")
    payments = relationship("PaymentAllocation", back_populates="invoice")
    documents = relationship("Document", back_populates="invoice")
    audit_logs = relationship("AuditLog", back_populates="invoice")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "invoice_number", name="uq_invoice_tenant_number"),
        Index("idx_invoice_status", "status"),
        Index("idx_invoice_date", "invoice_date"),
        Index("idx_invoice_customer", "customer_id"),
    )


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    # Line details
    description = Column(Text, nullable=False)
    quantity = Column(Numeric(10, 2), nullable=False, default=1)
    unit_type = Column(String(50))  # night, piece, month, etc.
    unit_price = Column(Numeric(10, 2), nullable=False)
    discount_percent = Column(Numeric(5, 2), default=0)
    discount_amount = Column(Numeric(10, 2), default=0)
    
    # Net amount (quantity * unit_price - discount)
    net_amount = Column(Numeric(10, 2), nullable=False)
    
    # Tax
    tax_rate_id = Column(Integer, ForeignKey("tax_rates.id"))
    tax_rate_value = Column(Numeric(5, 4))  # Snapshot of rate at invoice time
    tax_amount = Column(Numeric(10, 2), nullable=False, default=0)
    
    # Gross amount (net + tax)
    gross_amount = Column(Numeric(10, 2), nullable=False)
    
    # City tax flag
    city_tax_relevant = Column(Boolean, default=False)
    
    # Service period
    service_period_from = Column(Date)
    service_period_to = Column(Date)
    
    # Property/Unit
    property_id = Column(Integer, ForeignKey("properties.id"))
    unit_id = Column(Integer, ForeignKey("units.id"))
    cost_center_id = Column(Integer, ForeignKey("cost_centers.id"))
    
    # Accounting
    revenue_account = Column(String(20))  # Erlöskonto
    
    # Sort order
    sort_order = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    invoice = relationship("Invoice", back_populates="lines")
    tax_rate = relationship("TaxRate", back_populates="invoice_lines")
    property_ref = relationship("Property")
    unit = relationship("Unit")
    cost_center = relationship("CostCenter")


# ── Credit Notes ──

class CreditNote(Base):
    __tablename__ = "credit_notes"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    original_invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    # Credit note number
    credit_note_number = Column(String(50), nullable=False)
    
    # Status
    status = Column(SQLEnum(InvoiceStatus), nullable=False, default=InvoiceStatus.DRAFT)
    
    # Dates
    credit_note_date = Column(Date, nullable=False)
    
    # Amounts
    subtotal = Column(Numeric(10, 2), nullable=False, default=0)
    tax_amount = Column(Numeric(10, 2), nullable=False, default=0)
    total = Column(Numeric(10, 2), nullable=False, default=0)
    
    # Reason
    reason = Column(Text)
    
    # Snapshot
    snapshot_json = Column(Text)
    snapshot_hash = Column(String(64))
    
    # Timestamps
    issued_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    original_invoice = relationship("Invoice")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "credit_note_number", name="uq_credit_note_tenant_number"),
    )


# ── Payments ──

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # Payment details
    payment_date = Column(Date, nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="EUR")
    method = Column(SQLEnum(PaymentMethod), nullable=False)
    
    # Reference
    reference = Column(String(100))  # Bank reference, transaction ID, etc.
    notes = Column(Text)
    
    # For cash payments - reference to RKSV receipt
    cash_register_receipt_ref = Column(String(255))
    
    # Source
    source = Column(String(50))  # manual, bank_import, kross, etc.
    external_id = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    allocations = relationship("PaymentAllocation", back_populates="payment")


class PaymentAllocation(Base):
    __tablename__ = "payment_allocations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    # Allocated amount (can be partial)
    amount = Column(Numeric(10, 2), nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    payment = relationship("Payment", back_populates="allocations")
    invoice = relationship("Invoice", back_populates="payments")


# ── Documents ──

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"))
    
    # Document info
    document_type = Column(SQLEnum(DocumentType), nullable=False)
    filename = Column(String(255), nullable=False)
    mime_type = Column(String(100))
    
    # Storage
    storage_key = Column(String(500), nullable=False)  # Path in storage
    file_size = Column(Integer)
    file_hash = Column(String(64))  # SHA-256
    
    # Retention
    retention_class = Column(SQLEnum(RetentionClass))
    retention_until = Column(Date)
    
    # Template version
    template_version = Column(String(20))
    
    # Language
    language = Column(String(5), default="de")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    invoice = relationship("Invoice", back_populates="documents")


# ── Incoming Invoices ──

class IncomingInvoice(Base):
    __tablename__ = "incoming_invoices"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # Supplier
    supplier_name = Column(String(255))
    supplier_uid = Column(String(50))
    
    # Invoice details
    invoice_number = Column(String(100))
    invoice_date = Column(Date)
    due_date = Column(Date)
    
    # Amounts
    subtotal = Column(Numeric(10, 2))
    tax_amount = Column(Numeric(10, 2))
    total = Column(Numeric(10, 2))
    currency = Column(String(3), default="EUR")
    
    # Status
    status = Column(String(50), default="pending_review")  # pending_review, approved, rejected, paid
    
    # Source
    source = Column(String(50))  # upload, email, peppol, api
    source_file_hash = Column(String(64))
    
    # AI extraction
    extraction_confidence = Column(Numeric(3, 2))  # 0.00 to 1.00
    requires_review = Column(Boolean, default=False)
    
    # Notes
    notes = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    fields = relationship("ExtractionField", back_populates="incoming_invoice")
    documents = relationship("IncomingInvoiceDocument", back_populates="incoming_invoice")


class ExtractionField(Base):
    __tablename__ = "extraction_fields"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    incoming_invoice_id = Column(Integer, ForeignKey("incoming_invoices.id"), nullable=False)
    
    # Field info
    field_name = Column(String(100), nullable=False)  # supplier_name, total, etc.
    
    # Values
    raw_value = Column(Text)  # Original extracted value
    normalized_value = Column(Text)  # Cleaned/normalized value
    
    # Confidence
    confidence = Column(Numeric(3, 2))  # 0.00 to 1.00
    
    # Source
    source_page = Column(Integer)
    source_model = Column(String(100))  # OCR model used
    prompt_version = Column(String(20))
    
    # Manual review
    manually_confirmed = Column(Boolean, default=False)
    correction_author = Column(String(255))
    correction_timestamp = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    incoming_invoice = relationship("IncomingInvoice", back_populates="fields")


class IncomingInvoiceDocument(Base):
    __tablename__ = "incoming_invoice_documents"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    incoming_invoice_id = Column(Integer, ForeignKey("incoming_invoices.id"), nullable=False)
    
    # Document info
    filename = Column(String(255))
    mime_type = Column(String(100))
    
    # Storage
    storage_key = Column(String(500), nullable=False)
    file_size = Column(Integer)
    file_hash = Column(String(64))  # SHA-256
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    incoming_invoice = relationship("IncomingInvoice", back_populates="documents")


# ── E-Invoice Deliveries ──

class EInvoiceDelivery(Base):
    __tablename__ = "einvoice_deliveries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    # Provider
    provider = Column(String(100), nullable=False)  # mock, peppol, etc.
    
    # Sender/Receiver
    sender_peppol_id = Column(String(100))
    receiver_peppol_id = Column(String(100))
    
    # Message
    message_id = Column(String(255))
    external_id = Column(String(255))
    
    # Status
    status = Column(String(50), nullable=False)  # pending, sent, delivered, failed
    
    # Timestamps
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    
    # Validation
    validation_report = Column(Text)  # JSON with validation results
    
    # Error handling
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    dead_letter = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    invoice = relationship("Invoice")


# ── Exports ──

class Export(Base):
    __tablename__ = "exports"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # Export info
    export_type = Column(String(50), nullable=False)  # bmd_ntcs, city_tax, etc.
    
    # Period
    period_from = Column(Date, nullable=False)
    period_to = Column(Date, nullable=False)
    
    # File
    filename = Column(String(255))
    storage_key = Column(String(500))
    file_hash = Column(String(64))  # SHA-256
    
    # Stats
    line_count = Column(Integer)
    
    # Status
    status = Column(String(50), default="completed")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")


# ── Audit Log ──

class AuditLog(Base):
    __tablename__ = "audit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    invoice_id = Column(Integer, ForeignKey("invoices.id"))
    
    # Who
    user_id = Column(Integer, ForeignKey("users.id"))
    user_email = Column(String(255))
    
    # What
    action = Column(String(100), nullable=False)  # create, update, approve, issue, cancel, etc.
    entity_type = Column(String(50))  # invoice, payment, etc.
    entity_id = Column(Integer)
    
    # Changes
    old_value = Column(Text)  # JSON
    new_value = Column(Text)  # JSON
    
    # Context
    ip_address = Column(String(50))
    user_agent = Column(String(255))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    invoice = relationship("Invoice", back_populates="audit_logs")
    user = relationship("User")


# ── Kleinunternehmer Tracking ──

class KleinunternehmerTracking(Base):
    __tablename__ = "kleinunternehmer_tracking"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    year = Column(Integer, nullable=False)
    
    # Running total
    total_brutto = Column(Numeric(12, 2), nullable=False, default=0)
    
    # Thresholds
    limit_brutto = Column(Numeric(10, 2), nullable=False, default=55000)
    tolerance_brutto = Column(Numeric(10, 2), nullable=False, default=60500)
    
    # Warning levels
    warning_80_sent = Column(Boolean, default=False)
    warning_100_sent = Column(Boolean, default=False)
    warning_110_sent = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "year", name="uq_kleinunternehmer_tenant_year"),
    )


# ── BMD Account Mapping ──

class BmdAccountMapping(Base):
    __tablename__ = "bmd_account_mapping"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # Service type
    service_type = Column(String(100), nullable=False)  # accommodation, cleaning, parking, etc.
    
    # BMD accounts
    konto = Column(String(20), nullable=False)  # Main account
    gkonto = Column(String(20), nullable=False)  # Counter account
    
    # Tax
    steuercode = Column(String(10))  # 2=Inland, 9=IG, 79=RC, 19=EU
    
    # Validity
    valid_from = Column(Date, nullable=False)
    valid_until = Column(Date)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    tenant = relationship("Tenant")
    
    __table_args__ = (
        UniqueConstraint("tenant_id", "service_type", "valid_from", name="uq_bmd_mapping_tenant_service_from"),
    )
