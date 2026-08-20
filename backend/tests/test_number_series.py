"""
Tests for Number Series Service.
Includes concurrency test with 50 parallel requests.
"""

import pytest
from decimal import Decimal
from datetime import date
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.services.number_series import NumberSeriesService


class TestNumberSeries:
    """Test number series service."""
    
    def test_get_next_number(self, db_session, at_tenant):
        """Test getting next number from series."""
        service = NumberSeriesService(db_session, at_tenant)
        
        # Create series
        service.create_series("TEST", 2026, "TEST")
        
        # Get first number
        number = service.get_next_number("TEST", 2026)
        assert number == "TEST-2026-0001"
        
        # Get second number
        number = service.get_next_number("TEST", 2026)
        assert number == "TEST-2026-0002"
    
    def test_custom_format(self, db_session, at_tenant):
        """Test custom number format."""
        service = NumberSeriesService(db_session, at_tenant)
        
        service.create_series("CUSTOM", 2026, "C", "{PREFIX}{YY}{SEQ:03d}")
        
        number = service.get_next_number("CUSTOM", 2026)
        assert number == "C26001"
    
    def test_separate_series(self, db_session, at_tenant):
        """Test separate series dont interfere.
        service = NumberSeriesService(db_session, at_tenant)
        
        service.create_series(GAST, 2026, GAST)
        service.create_series(PM, 2026, PM)
        
        gast1 = service.get_next_number(GAST, 2026)
        pm1 = service.get_next_number(PM, 2026)
        gast2 = service.get_next_number(GAST, 2026)
        
        assert gast1 == GAST-2026-0001
        assert pm1 == PM-2026-0001
        assert gast2 == GAST-2026-0002
    
    def test_separate_years(self, db_session, at_tenant):
        Test separate years dont interfere."""
        service = NumberSeriesService(db_session, at_tenant)
        
        service.create_series("GAST", 2025, "GAST")
        service.create_series("GAST", 2026, "GAST")
        
        n2025 = service.get_next_number("GAST", 2025)
        n2026 = service.get_next_number("GAST", 2026)
        
        assert n2025 == "GAST-2025-0001"
        assert n2026 == "GAST-2026-0001"
    
    def test_duplicate_series_error(self, db_session, at_tenant):
        """Test creating duplicate series raises error."""
        service = NumberSeriesService(db_session, at_tenant)
        
        service.create_series("GAST", 2026, "GAST")
        
        with pytest.raises(ValueError):
            service.create_series("GAST", 2026, "GAST")
    
    def test_nonexistent_series_error(self, db_session, at_tenant):
        """Test getting number from nonexistent series raises error."""
        service = NumberSeriesService(db_session, at_tenant)
        
        with pytest.raises(ValueError):
            service.get_next_number("NONEXISTENT", 2026)
    
    def test_concurrency_50_requests(self, db_session, at_tenant):
        """
        Test concurrent number generation.
        
        This is a critical test: 50 parallel requests must never
        produce duplicate numbers.
        """
        service = NumberSeriesService(db_session, at_tenant)
        
        # Create series
        service.create_series("CONCURRENT", 2026, "CONC")
        db_session.commit()
        
        numbers = []
        errors = []
        
        def get_number():
            try:
                # Each thread needs its own session
                from app.db.base import SessionLocal
                thread_db = SessionLocal()
                thread_tenant = thread_db.query(type(at_tenant)).get(at_tenant.id)
                thread_service = NumberSeriesService(thread_db, thread_tenant)
                number = thread_service.get_next_number("CONCURRENT", 2026)
                thread_db.commit()
                thread_db.close()
                return number
            except Exception as e:
                return str(e)
        
        # Run 50 parallel requests
        with ThreadPoolExecutor(max_workers=50) as executor:
            futures = [executor.submit(get_number) for _ in range(50)]
            for future in as_completed(futures):
                result = future.result()
                if result.startswith("CONC"):
                    numbers.append(result)
                else:
                    errors.append(result)
        
        # Check no errors
        assert len(errors) == 0, f"Errors: {errors}"
        
        # Check all numbers are unique
        assert len(numbers) == 50, f"Expected 50 numbers, got {len(numbers)}"
        assert len(set(numbers)) == 50, f"Duplicate numbers found: {numbers}"
        
        # Check all numbers are sequential
        sorted_numbers = sorted(numbers)
        for i, num in enumerate(sorted_numbers, 1):
            expected = f"CONC-2026-{i:04d}"
            assert num == expected, f"Expected {expected}, got {num}"
    
    def test_get_series(self, db_session, at_tenant):
        """Test getting series info."""
        service = NumberSeriesService(db_session, at_tenant)
        
        service.create_series("GAST", 2026, "GAST")
        
        series = service.get_series("GAST", 2026)
        assert series is not None
        assert series.series_key == "GAST"
        assert series.year == 2026
        assert series.last_value == 0
    
    def test_get_all_series(self, db_session, at_tenant):
        """Test getting all series."""
        service = NumberSeriesService(db_session, at_tenant)
        
        service.create_series("GAST", 2026, "GAST")
        service.create_series("PM", 2026, "PM")
        
        all_series = service.get_all_series(2026)
        assert len(all_series) == 2
