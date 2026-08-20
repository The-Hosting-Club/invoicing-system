"""
Number Series Service.
Generates sequential invoice numbers with concurrency control.

Uses SELECT ... FOR UPDATE to prevent duplicate numbers.
"""

from datetime import date
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.models import NumberSeries, Tenant


class NumberSeriesService:
    """
    Number series service for generating invoice numbers.
    
    Uses pessimistic locking (SELECT FOR UPDATE) to ensure
    unique numbers even under high concurrency.
    """
    
    def __init__(self, db: Session, tenant: Tenant):
        self.db = db
        self.tenant = tenant
    
    def get_next_number(
        self,
        series_key: str,
        year: Optional[int] = None,
        format_pattern: str = "{PREFIX}-{YYYY}-{SEQ:04d}"
    ) -> str:
        """
        Get next number from series.
        
        Args:
            series_key: Series key (e.g., GAST, PM, SK)
            year: Year (default: current year)
            format_pattern: Number format pattern
        
        Returns:
            Formatted invoice number
        
        Raises:
            ValueError: If series not found
        """
        if year is None:
            year = date.today().year
        
        # Lock the row and increment
        # Using raw SQL for FOR UPDATE
        result = self.db.execute(
            text("""
                SELECT id, last_value 
                FROM number_series 
                WHERE tenant_id = :tenant_id 
                  AND series_key = :series_key 
                  AND year = :year
                FOR UPDATE
            """),
            {
                "tenant_id": self.tenant.id,
                "series_key": series_key,
                "year": year
            }
        ).fetchone()
        
        if not result:
            raise ValueError(f"Number series not found: {series_key}-{year}")
        
        series_id, last_value = result
        new_value = last_value + 1
        
        # Update
        self.db.execute(
            text("""
                UPDATE number_series 
                SET last_value = :new_value, updated_at = NOW()
                WHERE id = :id
            """),
            {"new_value": new_value, "id": series_id}
        )
        
        # Format number
        prefix = series_key  # Could be customized per series
        number = format_pattern.format(
            PREFIX=prefix,
            YYYY=year,
            SEQ=new_value
        )
        
        return number
    
    def create_series(
        self,
        series_key: str,
        year: int,
        prefix: Optional[str] = None,
        format_pattern: str = "{PREFIX}-{YYYY}-{SEQ:04d}"
    ) -> NumberSeries:
        """
        Create a new number series.
        
        Args:
            series_key: Series key
            year: Year
            prefix: Prefix for number (default: series_key)
            format_pattern: Number format pattern
        
        Returns:
            Created NumberSeries
        """
        existing = self.db.query(NumberSeries).filter(
            NumberSeries.tenant_id == self.tenant.id,
            NumberSeries.series_key == series_key,
            NumberSeries.year == year
        ).first()
        
        if existing:
            raise ValueError(f"Number series already exists: {series_key}-{year}")
        
        series = NumberSeries(
            tenant_id=self.tenant.id,
            series_key=series_key,
            year=year,
            last_value=0,
            prefix=prefix or series_key,
            format_pattern=format_pattern
        )
        
        self.db.add(series)
        self.db.flush()
        
        return series
    
    def get_series(self, series_key: str, year: Optional[int] = None) -> Optional[NumberSeries]:
        """Get number series info."""
        if year is None:
            year = date.today().year
        
        return self.db.query(NumberSeries).filter(
            NumberSeries.tenant_id == self.tenant.id,
            NumberSeries.series_key == series_key,
            NumberSeries.year == year
        ).first()
    
    def get_all_series(self, year: Optional[int] = None) -> list:
        """Get all number series for tenant."""
        query = self.db.query(NumberSeries).filter(
            NumberSeries.tenant_id == self.tenant.id
        )
        
        if year:
            query = query.filter(NumberSeries.year == year)
        
        return query.all()
