#!/usr/bin/env python3
"""
AquaHobbyist Backend API Testing Suite
Tests all endpoints for user and admin functionality
"""

import requests
import sys
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

class AquaHobbyistAPITester:
    def __init__(self, base_url="https://splashy-serve.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.user_token = None
        self.admin_token = None
        self.user_id = None
        self.admin_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            status = "✅ PASS"
        else:
            status = "❌ FAIL"
        
        result = {
            "test": name,
            "status": "PASS" if success else "FAIL",
            "details": details,
            "response_data": response_data
        }
        self.test_results.append(result)
        print(f"{status} - {name}: {details}")

    def make_request(self, method: str, endpoint: str, data: Dict = None, 
                    token: str = None, expected_status: int = 200) -> tuple:
        """Make HTTP request and return success status and response"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=data)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=headers)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            success = response.status_code == expected_status
            try:
                response_data = response.json()
            except:
                response_data = {"text": response.text, "status_code": response.status_code}

            return success, response_data

        except Exception as e:
            return False, {"error": str(e)}

    def test_user_auth(self):
        """Test user authentication flow"""
        print("\n🔐 Testing User Authentication...")
        
        # Test user login
        user_data = {
            "name": "Test User",
            "phone": "9876543210",
            "city": "Thane"
        }
        
        success, response = self.make_request('POST', 'auth/login', user_data)
        if success and 'token' in response:
            self.user_token = response['token']
            self.user_id = response['user']['id']
            self.log_test("User Login", True, f"User logged in successfully", response)
        else:
            self.log_test("User Login", False, f"Login failed: {response}")
            return False

        # Test get user profile
        success, response = self.make_request('GET', 'auth/me', token=self.user_token)
        if success:
            self.log_test("Get User Profile", True, f"Profile retrieved: {response['name']}")
        else:
            self.log_test("Get User Profile", False, f"Failed to get profile: {response}")

        return True

    def test_admin_auth(self):
        """Test admin authentication flow"""
        print("\n👑 Testing Admin Authentication...")
        
        # Test admin login
        admin_data = {
            "name": "Admin User",
            "phone": "9999999999",  # Admin phone from env
            "city": "Thane"
        }
        
        success, response = self.make_request('POST', 'auth/login', admin_data)
        if success and 'token' in response and response['user']['is_admin']:
            self.admin_token = response['token']
            self.admin_id = response['user']['id']
            self.log_test("Admin Login", True, f"Admin logged in successfully", response)
        else:
            self.log_test("Admin Login", False, f"Admin login failed: {response}")
            return False

        return True

    def test_booking_flow(self):
        """Test complete booking workflow"""
        print("\n📅 Testing Booking Flow...")
        
        if not self.user_token:
            self.log_test("Booking Flow", False, "No user token available")
            return False

        # Test availability check
        tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        success, response = self.make_request('GET', f'availability?date={tomorrow}', token=self.user_token)
        if success:
            available_slots = response.get('available_slots', [])
            self.log_test("Check Availability", True, f"Found {len(available_slots)} available slots")
        else:
            self.log_test("Check Availability", False, f"Failed to check availability: {response}")
            return False

        # Test create booking
        if available_slots:
            booking_data = {
                "service_type": "setup",
                "tank_size": "medium",
                "date": tomorrow,
                "time_slot": available_slots[0],
                "notes": "Test booking from API test"
            }
            
            success, response = self.make_request('POST', 'bookings', booking_data, token=self.user_token, expected_status=200)
            if success:
                booking_id = response.get('id')
                self.log_test("Create Booking", True, f"Booking created with ID: {booking_id}")
                
                # Test get user bookings
                success, response = self.make_request('GET', 'bookings', token=self.user_token)
                if success and len(response) > 0:
                    self.log_test("Get User Bookings", True, f"Retrieved {len(response)} bookings")
                    return booking_id
                else:
                    self.log_test("Get User Bookings", False, f"Failed to get bookings: {response}")
            else:
                self.log_test("Create Booking", False, f"Failed to create booking: {response}")
        else:
            self.log_test("Create Booking", False, "No available slots to book")

        return None

    def test_my_bookings_features(self, booking_id: str):
        """Test My Bookings reschedule and cancel features"""
        print("\n📋 Testing My Bookings Features...")
        
        if not self.user_token or not booking_id:
            self.log_test("My Bookings Features", False, "No user token or booking ID")
            return

        # Test reschedule booking
        day_after_tomorrow = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d')
        reschedule_data = {
            "new_date": day_after_tomorrow,
            "new_time": "02:00 PM"
        }
        
        success, response = self.make_request('PATCH', f'bookings/{booking_id}/reschedule', 
                                            reschedule_data, token=self.user_token)
        if success:
            self.log_test("Reschedule Booking", True, f"Booking rescheduled to {day_after_tomorrow} at 02:00 PM")
        else:
            self.log_test("Reschedule Booking", False, f"Failed to reschedule: {response}")

        # Test reschedule with invalid booking ID
        success, response = self.make_request('PATCH', 'bookings/invalid-id/reschedule', 
                                            reschedule_data, token=self.user_token, expected_status=404)
        if success:
            self.log_test("Reschedule Invalid Booking", True, "Correctly returned 404 for invalid booking")
        else:
            self.log_test("Reschedule Invalid Booking", False, f"Should have returned 404: {response}")

        # Test cancel booking
        success, response = self.make_request('PATCH', f'bookings/{booking_id}/cancel', 
                                            {}, token=self.user_token)
        if success:
            self.log_test("Cancel Booking", True, "Booking cancelled successfully")
        else:
            self.log_test("Cancel Booking", False, f"Failed to cancel: {response}")

        # Test cancel with invalid booking ID
        success, response = self.make_request('PATCH', 'bookings/invalid-id/cancel', 
                                            {}, token=self.user_token, expected_status=404)
        if success:
            self.log_test("Cancel Invalid Booking", True, "Correctly returned 404 for invalid booking")
        else:
            self.log_test("Cancel Invalid Booking", False, f"Should have returned 404: {response}")

        # Test reschedule cancelled booking (should fail)
        success, response = self.make_request('PATCH', f'bookings/{booking_id}/reschedule', 
                                            reschedule_data, token=self.user_token, expected_status=400)
        if success:
            self.log_test("Reschedule Cancelled Booking", True, "Correctly prevented reschedule of cancelled booking")
        else:
            self.log_test("Reschedule Cancelled Booking", False, f"Should have returned 400: {response}")

    def test_admin_booking_management(self, booking_id: str):
        """Test admin booking management"""
        print("\n🛠️ Testing Admin Booking Management...")
        
        if not self.admin_token or not booking_id:
            self.log_test("Admin Booking Management", False, "No admin token or booking ID")
            return

        # Test get all bookings (admin)
        success, response = self.make_request('GET', 'admin/bookings', token=self.admin_token)
        if success:
            self.log_test("Get All Bookings (Admin)", True, f"Retrieved {len(response)} bookings")
        else:
            self.log_test("Get All Bookings (Admin)", False, f"Failed to get bookings: {response}")

        # Test update booking status
        update_data = {"status": "confirmed"}
        success, response = self.make_request('PATCH', f'admin/bookings/{booking_id}', 
                                            update_data, token=self.admin_token)
        if success:
            self.log_test("Update Booking Status", True, f"Booking confirmed successfully")
        else:
            self.log_test("Update Booking Status", False, f"Failed to update booking: {response}")

    def test_review_flow(self):
        """Test review creation and management"""
        print("\n⭐ Testing Review Flow...")
        
        if not self.user_token:
            self.log_test("Review Flow", False, "No user token available")
            return None

        # Test create review
        review_data = {
            "rating": 5,
            "feedback": "Excellent service! Very professional and knowledgeable team."
        }
        
        success, response = self.make_request('POST', 'reviews', review_data, 
                                            token=self.user_token, expected_status=200)
        if success:
            review_id = response.get('id')
            self.log_test("Create Review", True, f"Review created with ID: {review_id}")
            
            # Test get my reviews
            success, response = self.make_request('GET', 'reviews/mine', token=self.user_token)
            if success:
                self.log_test("Get My Reviews", True, f"Retrieved {len(response)} reviews")
            else:
                self.log_test("Get My Reviews", False, f"Failed to get reviews: {response}")
                
            return review_id
        else:
            self.log_test("Create Review", False, f"Failed to create review: {response}")

        return None

    def test_admin_review_management(self, review_id: str):
        """Test admin review management"""
        print("\n📝 Testing Admin Review Management...")
        
        if not self.admin_token or not review_id:
            self.log_test("Admin Review Management", False, "No admin token or review ID")
            return

        # Test get all reviews (admin)
        success, response = self.make_request('GET', 'admin/reviews', token=self.admin_token)
        if success:
            self.log_test("Get All Reviews (Admin)", True, f"Retrieved {len(response)} reviews")
        else:
            self.log_test("Get All Reviews (Admin)", False, f"Failed to get reviews: {response}")

        # Test approve review
        success, response = self.make_request('PATCH', f'admin/reviews/{review_id}?status=approved', 
                                            {}, token=self.admin_token)
        if success:
            self.log_test("Approve Review", True, "Review approved successfully")
        else:
            self.log_test("Approve Review", False, f"Failed to approve review: {response}")

    def test_ai_chat(self):
        """Test AI chat functionality"""
        print("\n🤖 Testing AI Chat...")
        
        if not self.user_token:
            self.log_test("AI Chat", False, "No user token available")
            return

        # Test chat message
        chat_data = {"message": "How often should I feed my goldfish?"}
        
        success, response = self.make_request('POST', 'chat', chat_data, token=self.user_token)
        if success and 'response' in response:
            self.log_test("AI Chat", True, f"AI responded: {response['response'][:100]}...")
            
            # Test chat history
            success, response = self.make_request('GET', 'chat/history', token=self.user_token)
            if success:
                self.log_test("Get Chat History", True, f"Retrieved {len(response)} chat messages")
            else:
                self.log_test("Get Chat History", False, f"Failed to get chat history: {response}")
        else:
            self.log_test("AI Chat", False, f"AI chat failed: {response}")

    def test_admin_stats(self):
        """Test admin statistics"""
        print("\n📊 Testing Admin Statistics...")
        
        if not self.admin_token:
            self.log_test("Admin Stats", False, "No admin token available")
            return

        success, response = self.make_request('GET', 'admin/stats', token=self.admin_token)
        if success and 'bookings' in response and 'reviews' in response:
            self.log_test("Get Admin Stats", True, f"Stats retrieved successfully")
        else:
            self.log_test("Get Admin Stats", False, f"Failed to get stats: {response}")

    def run_all_tests(self):
        """Run complete test suite"""
        print("🚀 Starting AquaHobbyist API Test Suite...")
        print(f"Testing against: {self.base_url}")
        
        # Test authentication
        if not self.test_user_auth():
            print("❌ User authentication failed - stopping tests")
            return self.generate_report()
            
        if not self.test_admin_auth():
            print("❌ Admin authentication failed - continuing with user tests only")

        # Test booking flow
        booking_id = self.test_booking_flow()
        
        # Test My Bookings features (reschedule/cancel)
        if booking_id:
            self.test_my_bookings_features(booking_id)
        
        # Test admin booking management
        if self.admin_token and booking_id:
            self.test_admin_booking_management(booking_id)

        # Test review flow
        review_id = self.test_review_flow()
        
        # Test admin review management
        if self.admin_token and review_id:
            self.test_admin_review_management(review_id)

        # Test AI chat
        self.test_ai_chat()

        # Test admin stats
        if self.admin_token:
            self.test_admin_stats()

        return self.generate_report()

    def generate_report(self):
        """Generate test report"""
        print(f"\n📋 Test Results Summary:")
        print(f"Tests Run: {self.tests_run}")
        print(f"Tests Passed: {self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        failed_tests = [t for t in self.test_results if t['status'] == 'FAIL']
        if failed_tests:
            print(f"\n❌ Failed Tests ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['details']}")

        return {
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "failed_tests": len(failed_tests),
            "success_rate": round(self.tests_passed/self.tests_run*100, 1) if self.tests_run > 0 else 0,
            "test_results": self.test_results,
            "failed_tests_details": failed_tests
        }

def main():
    tester = AquaHobbyistAPITester()
    report = tester.run_all_tests()
    
    # Save detailed report
    with open('/app/backend_test_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n📄 Detailed report saved to: /app/backend_test_report.json")
    
    # Return appropriate exit code
    return 0 if report['success_rate'] >= 80 else 1

if __name__ == "__main__":
    sys.exit(main())