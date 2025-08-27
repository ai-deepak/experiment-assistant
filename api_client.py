#!/usr/bin/env python3
"""
Simple API Client for Insurance Service API
This script contains functions to call all API endpoints and get responses
"""

import requests
import json
from datetime import datetime

# API Configuration
BASE_URL = "http://localhost:8000"
HEADERS = {"Content-Type": "application/json"}

def test_health_check():
    """Test the health check endpoint"""
    print("🔍 Testing Health Check...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"✅ Status: {response.status_code}")
        print(f"📊 Response: {json.dumps(response.json(), indent=2)}")
        return response.json()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to API server")
        print("💡 Make sure the server is running: python insurance_api.py")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def get_policy_details(user_id: str):
    """Get policy details for a specific user"""
    print(f"🔍 Getting policy details for user: {user_id}")
    try:
        response = requests.get(f"{BASE_URL}/policy_details", params={"user_id": user_id})
        print(f"✅ Status: {response.status_code}")
        if response.status_code == 200:
            print(f"📊 Policy Details: {json.dumps(response.json(), indent=2)}")
        else:
            print(f"❌ Error: {response.json()}")
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def get_claim_status(claim_id: str):
    """Get status of a specific claim"""
    print(f"🔍 Getting claim status for claim: {claim_id}")
    try:
        response = requests.get(f"{BASE_URL}/claims", params={"claim_id": claim_id})
        print(f"✅ Status: {response.status_code}")
        if response.status_code == 200:
            print(f"📊 Claim Status: {json.dumps(response.json(), indent=2)}")
        else:
            print(f"❌ Error: {response.json()}")
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def submit_claim(policy_id: str, damage_description: str, vehicle: str, photos: list = None):
    """Submit a new claim"""
    print(f"🔍 Submitting new claim for policy: {policy_id}")
    
    claim_data = {
        "policy_id": policy_id,
        "damage_description": damage_description,
        "vehicle": vehicle
    }
    
    if photos:
        claim_data["photos"] = photos
    
    print(f"📝 Claim Data: {json.dumps(claim_data, indent=2)}")
    
    try:
        response = requests.post(f"{BASE_URL}/claims", json=claim_data, headers=HEADERS)
        print(f"✅ Status: {response.status_code}")
        if response.status_code == 201:
            print(f"📊 Claim Submitted: {json.dumps(response.json(), indent=2)}")
        else:
            print(f"❌ Error: {response.json()}")
        return response.json() if response.status_code == 201 else None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def calculate_premium(policy_id: str, current_coverage: float, new_coverage: float):
    """Calculate new premium for coverage increase"""
    print(f"🔍 Calculating premium for policy: {policy_id}")
    
    premium_data = {
        "policy_id": policy_id,
        "current_coverage": current_coverage,
        "new_coverage": new_coverage
    }
    
    print(f"📝 Premium Request: {json.dumps(premium_data, indent=2)}")
    
    try:
        response = requests.post(f"{BASE_URL}/premium", json=premium_data, headers=HEADERS)
        print(f"✅ Status: {response.status_code}")
        if response.status_code == 200:
            print(f"📊 Premium Calculation: {json.dumps(response.json(), indent=2)}")
        else:
            print(f"❌ Error: {response.json()}")
        return response.json() if response.status_code == 200 else None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def get_api_info():
    """Get API information and available endpoints"""
    print("🔍 Getting API information...")
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"✅ Status: {response.status_code}")
        print(f"📊 API Info: {json.dumps(response.json(), indent=2)}")
        return response.json()
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def demo_all_endpoints():
    """Demonstrate all API endpoints with sample data"""
    print("🚀 Insurance API - Complete Demo")
    print("=" * 50)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"API Base URL: {BASE_URL}")
    print("=" * 50)
    
    # Test 1: Health Check
    print("\n" + "="*30)
    test_health_check()
    
    # Test 2: API Info
    print("\n" + "="*30)
    get_api_info()
    
    # Test 3: Get Policy Details
    print("\n" + "="*30)
    print("📋 Testing Policy Details Endpoint")
    get_policy_details("USER-001")  # Gold Plan
    get_policy_details("USER-002")  # Silver Plan
    get_policy_details("USER-003")  # Platinum Plan
    get_policy_details("USER-999")  # Non-existent user
    
    # Test 4: Get Claim Status
    print("\n" + "="*30)
    print("📋 Testing Claim Status Endpoint")
    get_claim_status("98765")  # In Review
    get_claim_status("98766")  # Approved
    get_claim_status("98767")  # Submitted
    get_claim_status("99999")  # Non-existent claim
    
    # Test 5: Submit Claims
    print("\n" + "="*30)
    print("📋 Testing Claim Submission Endpoint")
    submit_claim(
        policy_id="POL-1001",
        damage_description="Front bumper damage from parking lot incident",
        vehicle="2022 Toyota Camry",
        photos=["damage_001.jpg", "damage_002.jpg"]
    )
    
    submit_claim(
        policy_id="POL-1002",
        damage_description="Windshield crack from road debris",
        vehicle="2021 Honda Civic"
    )
    
    submit_claim(
        policy_id="POL-9999",  # Invalid policy
        damage_description="Test claim with invalid policy",
        vehicle="Test Vehicle"
    )
    
    # Test 6: Premium Calculation
    print("\n" + "="*30)
    print("📋 Testing Premium Calculation Endpoint")
    calculate_premium("POL-1001", 50000, 80000)      # Valid increase
    calculate_premium("POL-1003", 100000, 150000)    # Another valid increase
    calculate_premium("POL-1001", 50000, 30000)      # Invalid decrease
    calculate_premium("POL-1001", 50000, 50000)      # Same coverage (invalid)
    calculate_premium("POL-9999", 50000, 80000)      # Non-existent policy
    
    print("\n" + "="*50)
    print("🎉 Demo completed!")
    print("="*50)

def interactive_mode():
    """Interactive mode for testing specific endpoints"""
    print("🎮 Interactive API Testing Mode")
    print("=" * 40)
    
    while True:
        print("\nAvailable options:")
        print("1. Health Check")
        print("2. Get Policy Details")
        print("3. Get Claim Status")
        print("4. Submit Claim")
        print("5. Calculate Premium")
        print("6. Get API Info")
        print("0. Exit")
        
        choice = input("\nEnter your choice (0-6): ").strip()
        
        if choice == "0":
            print("👋 Goodbye!")
            break
        elif choice == "1":
            test_health_check()
        elif choice == "2":
            user_id = input("Enter user ID (e.g., USER-001): ").strip()
            if user_id:
                get_policy_details(user_id)
        elif choice == "3":
            claim_id = input("Enter claim ID (e.g., 98765): ").strip()
            if claim_id:
                get_claim_status(claim_id)
        elif choice == "4":
            policy_id = input("Enter policy ID (e.g., POL-1001): ").strip()
            damage_desc = input("Enter damage description: ").strip()
            vehicle = input("Enter vehicle details: ").strip()
            photos_input = input("Enter photos (comma-separated, optional): ").strip()
            
            photos = [p.strip() for p in photos_input.split(",")] if photos_input else None
            submit_claim(policy_id, damage_desc, vehicle, photos)
        elif choice == "5":
            policy_id = input("Enter policy ID (e.g., POL-1001): ").strip()
            try:
                current_coverage = float(input("Enter current coverage: "))
                new_coverage = float(input("Enter new coverage: "))
                calculate_premium(policy_id, current_coverage, new_coverage)
            except ValueError:
                print("❌ Invalid coverage values. Please enter numbers.")
        elif choice == "6":
            get_api_info()
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    print("🚗 Insurance API Client")
    print("=" * 30)
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ API server is running!")
        else:
            print("⚠️  API server responded with error")
    except:
        print("❌ API server is not running")
        print("💡 Start the server with: python insurance_api.py")
        print()
    
    print("\nChoose mode:")
    print("1. Run complete demo")
    print("2. Interactive mode")
    
    mode = input("Enter mode (1 or 2): ").strip()
    
    if mode == "1":
        demo_all_endpoints()
    elif mode == "2":
        interactive_mode()
    else:
        print("❌ Invalid mode. Running complete demo...")
        demo_all_endpoints() 