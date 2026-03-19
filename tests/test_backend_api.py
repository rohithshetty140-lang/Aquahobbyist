"""
Backend API Tests for Aquaworld Nature Gallery
Testing: Gallery, AMC, Bookings, Admin features
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://service-shop-11.preview.emergentagent.com').rstrip('/')

# Test credentials
ADMIN_PHONE = "9221802706"
ADMIN_NAME = "Admin"
CUSTOMER_PHONE = "1234567890"
CUSTOMER_NAME = "Test User"
UNREGISTERED_PHONE = "9999888877"


class TestAuthAndBasics:
    """Basic auth and health tests"""
    
    def test_admin_login(self):
        """Admin can login and get token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "name": ADMIN_NAME,
            "phone": ADMIN_PHONE,
            "city": "Thane"
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in response"
        assert data["user"]["is_admin"] == True, "User is not admin"
        print(f"Admin login successful, is_admin: {data['user']['is_admin']}")
        return data["token"]

    def test_customer_login(self):
        """Customer can login and get token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "name": CUSTOMER_NAME,
            "phone": CUSTOMER_PHONE,
            "city": "Thane"
        })
        assert response.status_code == 200, f"Customer login failed: {response.text}"
        data = response.json()
        assert "token" in data, "No token in response"
        print(f"Customer login successful, is_admin: {data['user']['is_admin']}")
        return data["token"]


class TestGalleryAPI:
    """Gallery CRUD API Tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin token for authenticated requests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "name": ADMIN_NAME,
            "phone": ADMIN_PHONE,
            "city": "Thane"
        })
        self.admin_token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_get_gallery_public(self):
        """GET /api/gallery returns array (public endpoint)"""
        response = requests.get(f"{BASE_URL}/api/gallery")
        assert response.status_code == 200, f"Gallery GET failed: {response.text}"
        data = response.json()
        assert isinstance(data, list), "Gallery should return a list"
        print(f"Gallery has {len(data)} items")
    
    def test_admin_can_upload_gallery(self):
        """POST /api/admin/gallery can upload image with notes"""
        # Create a small test image
        import io
        from PIL import Image
        
        # Create a simple test image
        img = Image.new('RGB', (100, 100), color='blue')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes.seek(0)
        
        files = {'file': ('test_image.jpg', img_bytes, 'image/jpeg')}
        data = {'notes': 'Test gallery upload'}
        
        response = requests.post(
            f"{BASE_URL}/api/admin/gallery",
            files=files,
            data=data,
            headers=self.headers
        )
        assert response.status_code == 200, f"Gallery upload failed: {response.text}"
        result = response.json()
        assert "id" in result, "No id in response"
        assert "image_url" in result, "No image_url in response"
        assert result["notes"] == "Test gallery upload"
        print(f"Gallery item created: {result['id']}")
        return result["id"]


class TestAMCAPI:
    """AMC (Annual Maintenance Contract) API Tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin token for authenticated requests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "name": ADMIN_NAME,
            "phone": ADMIN_PHONE,
            "city": "Thane"
        })
        self.admin_token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_create_amc_with_unregistered_phone_succeeds(self):
        """POST /api/admin/amc with unregistered phone should NOT return 404"""
        # This is the key fix - AMC creation should work even for non-registered phones
        from datetime import datetime, timedelta
        
        start_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        
        response = requests.post(f"{BASE_URL}/api/admin/amc", json={
            "customer_phone": UNREGISTERED_PHONE,
            "plan_name": "monthly",
            "total_visits": 12,
            "service_type": "maintenance",
            "tank_size": "medium",
            "start_date": start_date,
            "visit_interval_days": 30,
            "notes": "Test AMC for unregistered customer"
        }, headers=self.headers)
        
        # Should NOT be 404 - this was the bug we're testing for
        assert response.status_code != 404, f"AMC creation returned 404 for unregistered phone - BUG!"
        assert response.status_code == 200 or response.status_code == 201, f"AMC creation failed: {response.text}"
        
        data = response.json()
        # API returns nested structure: {"amc": {...}, "visits": [...]}
        assert "amc" in data or "id" in data, "No amc or id in response"
        amc_data = data.get("amc", data)
        assert amc_data.get("customer_phone") == UNREGISTERED_PHONE
        print(f"AMC created successfully for unregistered phone: {amc_data.get('id')}")
    
    def test_get_all_amc_plans(self):
        """GET /api/admin/amc returns list of AMC plans"""
        response = requests.get(f"{BASE_URL}/api/admin/amc", headers=self.headers)
        assert response.status_code == 200, f"GET AMC failed: {response.text}"
        data = response.json()
        assert isinstance(data, list), "AMC should return a list"
        print(f"Found {len(data)} AMC plans")
    
    def test_complete_visit_endpoint(self):
        """POST /api/admin/amc/{id}/complete-visit works"""
        # First create an AMC plan
        from datetime import datetime, timedelta
        start_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        create_response = requests.post(f"{BASE_URL}/api/admin/amc", json={
            "customer_phone": "8888777766",
            "plan_name": "quarterly",
            "total_visits": 4,
            "service_type": "maintenance",
            "tank_size": "small",
            "start_date": start_date,
            "visit_interval_days": 90,
            "notes": "Test visit completion"
        }, headers=self.headers)
        
        assert create_response.status_code == 200 or create_response.status_code == 201
        create_data = create_response.json()
        # API returns nested structure
        amc_data = create_data.get("amc", create_data)
        amc_id = amc_data["id"]
        
        # Now complete a visit
        response = requests.post(
            f"{BASE_URL}/api/admin/amc/{amc_id}/complete-visit",
            headers=self.headers
        )
        assert response.status_code == 200, f"Complete visit failed: {response.text}"
        data = response.json()
        assert "total_completed" in data, "No total_completed in response"
        print(f"Visit completed. Total completed: {data['total_completed']}")
    
    def test_edit_amc_plan(self):
        """PUT /api/admin/amc/{id} can edit plan"""
        # First create an AMC plan
        from datetime import datetime, timedelta
        start_date = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
        
        create_response = requests.post(f"{BASE_URL}/api/admin/amc", json={
            "customer_phone": "7777666655",
            "plan_name": "monthly",
            "total_visits": 12,
            "service_type": "maintenance",
            "tank_size": "large",
            "start_date": start_date,
            "visit_interval_days": 30,
            "notes": "Original notes"
        }, headers=self.headers)
        
        assert create_response.status_code == 200 or create_response.status_code == 201
        create_data = create_response.json()
        # API returns nested structure
        amc_data = create_data.get("amc", create_data)
        amc_id = amc_data["id"]
        
        # Edit the plan
        response = requests.put(f"{BASE_URL}/api/admin/amc/{amc_id}", json={
            "plan_name": "yearly",
            "notes": "Updated notes via edit",
            "status": "active"
        }, headers=self.headers)
        
        assert response.status_code == 200, f"Edit AMC failed: {response.text}"
        data = response.json()
        assert data["plan_name"] == "yearly", f"Plan name not updated: {data}"
        assert data["notes"] == "Updated notes via edit", f"Notes not updated: {data}"
        print(f"AMC plan edited successfully: {amc_id}")


class TestBookingsAPI:
    """Booking management API Tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin and customer tokens"""
        admin_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "name": ADMIN_NAME,
            "phone": ADMIN_PHONE,
            "city": "Thane"
        })
        self.admin_token = admin_response.json()["token"]
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        customer_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "name": CUSTOMER_NAME,
            "phone": CUSTOMER_PHONE,
            "city": "Thane"
        })
        self.customer_token = customer_response.json()["token"]
        self.customer_headers = {"Authorization": f"Bearer {self.customer_token}"}
    
    def test_get_admin_bookings(self):
        """GET /api/admin/bookings returns list"""
        response = requests.get(f"{BASE_URL}/api/admin/bookings", headers=self.admin_headers)
        assert response.status_code == 200, f"GET bookings failed: {response.text}"
        data = response.json()
        assert isinstance(data, list), "Bookings should return a list"
        print(f"Found {len(data)} bookings")
        
        # Check if there are any rescheduled bookings to test the admin actions
        rescheduled = [b for b in data if b.get("status") == "rescheduled"]
        requested = [b for b in data if b.get("status") == "requested"]
        print(f"Requested bookings: {len(requested)}, Rescheduled bookings: {len(rescheduled)}")


class TestAdminDashboardAPIs:
    """Admin dashboard related API tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "name": ADMIN_NAME,
            "phone": ADMIN_PHONE,
            "city": "Thane"
        })
        self.admin_token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_admin_stats(self):
        """GET /api/admin/stats returns dashboard statistics"""
        response = requests.get(f"{BASE_URL}/api/admin/stats", headers=self.headers)
        assert response.status_code == 200, f"Stats failed: {response.text}"
        data = response.json()
        assert "bookings" in data, "No bookings stats"
        assert "reviews" in data, "No reviews stats"
        assert "users" in data, "No users count"
        print(f"Stats: bookings={data['bookings']['total']}, users={data['users']}")
    
    def test_admin_config(self):
        """GET /api/admin/config returns app configuration"""
        response = requests.get(f"{BASE_URL}/api/admin/config", headers=self.headers)
        assert response.status_code == 200, f"Config failed: {response.text}"
        data = response.json()
        assert "admin_phone" in data, "No admin_phone in config"
        print(f"Admin config loaded: admin_phone={data.get('admin_phone')}")
    
    def test_admin_orders(self):
        """GET /api/admin/orders returns list"""
        response = requests.get(f"{BASE_URL}/api/admin/orders", headers=self.headers)
        assert response.status_code == 200, f"Orders failed: {response.text}"
        data = response.json()
        assert isinstance(data, list), "Orders should return a list"
        print(f"Found {len(data)} orders")
    
    def test_export_bookings(self):
        """GET /api/admin/export/bookings returns CSV"""
        response = requests.get(f"{BASE_URL}/api/admin/export/bookings", headers=self.headers)
        assert response.status_code == 200, f"Export failed: {response.text}"
        assert "text/csv" in response.headers.get("content-type", "")
        print("Export endpoint working - returns CSV")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
