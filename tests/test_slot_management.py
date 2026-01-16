"""
Test suite for Slot Management and Export features
- Admin slot settings (working days, time slots, blocked dates)
- Availability endpoint with slot settings
- Export bookings to CSV
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_CREDENTIALS = {"name": "Admin", "phone": "9221802706", "city": "Thane"}
USER_CREDENTIALS = {"name": "TestUser", "phone": "1234567890", "city": "Thane"}


class TestSlotManagement:
    """Test slot management endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
    def get_admin_token(self):
        """Get admin authentication token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDENTIALS)
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        return response.json()["token"]
    
    def get_user_token(self):
        """Get regular user authentication token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json=USER_CREDENTIALS)
        assert response.status_code == 200, f"User login failed: {response.text}"
        return response.json()["token"]
    
    # ============== ADMIN SLOT SETTINGS TESTS ==============
    
    def test_get_admin_slots_requires_auth(self):
        """Test that GET /api/admin/slots requires authentication"""
        response = self.session.get(f"{BASE_URL}/api/admin/slots")
        assert response.status_code == 403 or response.status_code == 401
        print("✓ GET /api/admin/slots requires authentication")
    
    def test_get_admin_slots_requires_admin(self):
        """Test that GET /api/admin/slots requires admin role"""
        token = self.get_user_token()
        response = self.session.get(
            f"{BASE_URL}/api/admin/slots",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ GET /api/admin/slots requires admin role")
    
    def test_get_admin_slots_success(self):
        """Test GET /api/admin/slots returns slot settings"""
        token = self.get_admin_token()
        response = self.session.get(
            f"{BASE_URL}/api/admin/slots",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "working_days" in data, "Response should contain working_days"
        assert "time_slots" in data, "Response should contain time_slots"
        assert "disabled_dates" in data, "Response should contain disabled_dates"
        assert isinstance(data["working_days"], list), "working_days should be a list"
        assert isinstance(data["time_slots"], list), "time_slots should be a list"
        assert isinstance(data["disabled_dates"], list), "disabled_dates should be a list"
        print(f"✓ GET /api/admin/slots returns: {len(data['working_days'])} working days, {len(data['time_slots'])} time slots")
    
    def test_update_admin_slots_success(self):
        """Test PUT /api/admin/slots updates slot settings"""
        token = self.get_admin_token()
        
        # Update slot settings
        new_settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            "time_slots": ["09:00 AM", "10:00 AM", "11:00 AM", "02:00 PM", "03:00 PM"],
            "disabled_dates": []
        }
        
        response = self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=new_settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["working_days"] == new_settings["working_days"], "working_days should match"
        assert data["time_slots"] == new_settings["time_slots"], "time_slots should match"
        print("✓ PUT /api/admin/slots updates settings successfully")
    
    def test_update_slots_with_blocked_dates(self):
        """Test updating slots with blocked dates"""
        token = self.get_admin_token()
        
        # Get a future date to block
        future_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        
        new_settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "time_slots": ["09:00 AM", "10:00 AM", "11:00 AM", "12:00 PM", "02:00 PM", "03:00 PM", "04:00 PM", "05:00 PM"],
            "disabled_dates": [future_date]
        }
        
        response = self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=new_settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert future_date in data["disabled_dates"], f"Blocked date {future_date} should be in disabled_dates"
        print(f"✓ PUT /api/admin/slots with blocked date {future_date} works")
    
    # ============== PUBLIC SLOT SETTINGS TESTS ==============
    
    def test_get_public_slot_settings(self):
        """Test GET /api/slot-settings returns public slot settings"""
        response = self.session.get(f"{BASE_URL}/api/slot-settings")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "working_days" in data, "Response should contain working_days"
        assert "disabled_dates" in data, "Response should contain disabled_dates"
        # Note: time_slots is not exposed in public endpoint
        print(f"✓ GET /api/slot-settings returns public settings: {len(data['working_days'])} working days")
    
    # ============== AVAILABILITY TESTS ==============
    
    def test_availability_working_day(self):
        """Test availability on a working day"""
        # First, ensure Monday is a working day
        token = self.get_admin_token()
        settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "time_slots": ["09:00 AM", "10:00 AM", "11:00 AM", "02:00 PM"],
            "disabled_dates": []
        }
        self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Find next Monday
        today = datetime.now()
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        next_monday = (today + timedelta(days=days_until_monday)).strftime("%Y-%m-%d")
        
        response = self.session.get(f"{BASE_URL}/api/availability?date={next_monday}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["date"] == next_monday, "Date should match"
        assert data["day_off"] == False, "Monday should not be a day off"
        assert "available_slots" in data, "Response should contain available_slots"
        print(f"✓ GET /api/availability for working day {next_monday}: {len(data['available_slots'])} slots available")
    
    def test_availability_non_working_day(self):
        """Test availability on a non-working day (Sunday)"""
        # First, ensure Sunday is NOT a working day
        token = self.get_admin_token()
        settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "time_slots": ["09:00 AM", "10:00 AM", "11:00 AM", "02:00 PM"],
            "disabled_dates": []
        }
        self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Find next Sunday
        today = datetime.now()
        days_until_sunday = (6 - today.weekday()) % 7
        if days_until_sunday == 0:
            days_until_sunday = 7
        next_sunday = (today + timedelta(days=days_until_sunday)).strftime("%Y-%m-%d")
        
        response = self.session.get(f"{BASE_URL}/api/availability?date={next_sunday}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["date"] == next_sunday, "Date should match"
        assert data["day_off"] == True, "Sunday should be a day off"
        assert data["reason"] == "non_working_day", "Reason should be non_working_day"
        assert data["available_slots"] == [], "No slots should be available on day off"
        print(f"✓ GET /api/availability for non-working day {next_sunday}: day_off=True, reason=non_working_day")
    
    def test_availability_blocked_date(self):
        """Test availability on a blocked date"""
        token = self.get_admin_token()
        
        # Find next Tuesday and block it
        today = datetime.now()
        days_until_tuesday = (1 - today.weekday()) % 7
        if days_until_tuesday == 0:
            days_until_tuesday = 7
        next_tuesday = (today + timedelta(days=days_until_tuesday)).strftime("%Y-%m-%d")
        
        settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "time_slots": ["09:00 AM", "10:00 AM", "11:00 AM", "02:00 PM"],
            "disabled_dates": [next_tuesday]
        }
        self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        response = self.session.get(f"{BASE_URL}/api/availability?date={next_tuesday}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["date"] == next_tuesday, "Date should match"
        assert data["day_off"] == True, "Blocked date should be a day off"
        assert data["reason"] == "blocked_date", "Reason should be blocked_date"
        assert data["available_slots"] == [], "No slots should be available on blocked date"
        print(f"✓ GET /api/availability for blocked date {next_tuesday}: day_off=True, reason=blocked_date")
    
    # ============== EXPORT TESTS ==============
    
    def test_export_bookings_requires_auth(self):
        """Test that export endpoint requires authentication"""
        response = self.session.get(f"{BASE_URL}/api/admin/export/bookings")
        assert response.status_code == 403 or response.status_code == 401
        print("✓ GET /api/admin/export/bookings requires authentication")
    
    def test_export_bookings_requires_admin(self):
        """Test that export endpoint requires admin role"""
        token = self.get_user_token()
        response = self.session.get(
            f"{BASE_URL}/api/admin/export/bookings",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ GET /api/admin/export/bookings requires admin role")
    
    def test_export_bookings_success(self):
        """Test export bookings returns CSV"""
        token = self.get_admin_token()
        response = self.session.get(
            f"{BASE_URL}/api/admin/export/bookings",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Check content type
        content_type = response.headers.get("content-type", "")
        assert "text/csv" in content_type, f"Expected text/csv, got {content_type}"
        
        # Check content disposition header
        content_disposition = response.headers.get("content-disposition", "")
        assert "attachment" in content_disposition, "Should have attachment disposition"
        assert ".csv" in content_disposition, "Filename should have .csv extension"
        
        # Check CSV content
        csv_content = response.text
        assert "Booking ID" in csv_content, "CSV should have Booking ID header"
        assert "Customer Name" in csv_content, "CSV should have Customer Name header"
        assert "Phone" in csv_content, "CSV should have Phone header"
        assert "Service Type" in csv_content, "CSV should have Service Type header"
        
        print(f"✓ GET /api/admin/export/bookings returns valid CSV ({len(csv_content)} bytes)")
    
    # ============== INTEGRATION TESTS ==============
    
    def test_slot_settings_reflect_in_availability(self):
        """Test that slot settings changes reflect in availability endpoint"""
        token = self.get_admin_token()
        
        # Set specific time slots
        custom_slots = ["08:00 AM", "12:00 PM", "04:00 PM"]
        settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "time_slots": custom_slots,
            "disabled_dates": []
        }
        
        response = self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        # Find next working day (Monday)
        today = datetime.now()
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        next_monday = (today + timedelta(days=days_until_monday)).strftime("%Y-%m-%d")
        
        # Check availability
        response = self.session.get(f"{BASE_URL}/api/availability?date={next_monday}")
        assert response.status_code == 200
        
        data = response.json()
        # Available slots should be from custom_slots (minus any booked)
        for slot in data["available_slots"]:
            assert slot in custom_slots, f"Slot {slot} should be in custom slots"
        
        print(f"✓ Slot settings reflect in availability: {data['available_slots']}")
    
    def test_toggle_working_day_affects_availability(self):
        """Test that toggling a working day affects availability"""
        token = self.get_admin_token()
        
        # Find next Saturday
        today = datetime.now()
        days_until_saturday = (5 - today.weekday()) % 7
        if days_until_saturday == 0:
            days_until_saturday = 7
        next_saturday = (today + timedelta(days=days_until_saturday)).strftime("%Y-%m-%d")
        
        # First, make Saturday a working day
        settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "time_slots": ["09:00 AM", "10:00 AM"],
            "disabled_dates": []
        }
        self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        response = self.session.get(f"{BASE_URL}/api/availability?date={next_saturday}")
        data = response.json()
        assert data["day_off"] == False, "Saturday should be available"
        
        # Now remove Saturday from working days
        settings["working_days"] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        response = self.session.get(f"{BASE_URL}/api/availability?date={next_saturday}")
        data = response.json()
        assert data["day_off"] == True, "Saturday should now be a day off"
        assert data["reason"] == "non_working_day"
        
        print(f"✓ Toggling working day affects availability correctly")
        
        # Restore Saturday as working day
        settings["working_days"] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        self.session.put(
            f"{BASE_URL}/api/admin/slots",
            json=settings,
            headers={"Authorization": f"Bearer {token}"}
        )


class TestCleanup:
    """Cleanup test data and restore defaults"""
    
    def test_restore_default_settings(self):
        """Restore default slot settings after tests"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        response = session.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDENTIALS)
        token = response.json()["token"]
        
        default_settings = {
            "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "time_slots": ["09:00 AM", "10:00 AM", "11:00 AM", "12:00 PM", "02:00 PM", "03:00 PM", "04:00 PM", "05:00 PM"],
            "disabled_dates": []
        }
        
        response = session.put(
            f"{BASE_URL}/api/admin/slots",
            json=default_settings,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        print("✓ Default slot settings restored")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
