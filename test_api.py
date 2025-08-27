#!/usr/bin/env python3
"""
Test script for the Insurance Service API
This script demonstrates all endpoints with sample data
"""

import requests
import json
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test the health check endpoint"""
    print("=" * 50)
    print("Testing Health Check Endpoint")
    print("=" * 50)
    
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_root_endpoint():
    """Test the root endpoint"""
    print("=" * 50)
    print("Testing Root Endpoint")
    print("=" * 50)
    
    response = requests.get(f"{BASE_URL}/")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_get_policy_details():
    """Test getting policy details for different users"""
    print("=" * 50)
    print("Testing Get Policy Details Endpoint")
    print("=" * 50)
    
    # Test with existing users
    test_users = ["USER-001", "USER-002", "USER-003"]
    
    for user_id in test_users:
        print(f"Getting policy for user: {user_id}")
        response = requests.get(f"{BASE_URL}/policy_details", params={"user_id": user_id})
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print(f"Response: {json.dumps(response.json(), indent=2)}")
        else:
            print(f"Error: {response.json()}")
        print()
    
    # Test with non-existent user
    print("Testing with non-existent user: USER-999")
    response = requests.get(f"{BASE_URL}/policy_details", params={"user_id": "USER-999"})
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_get_claim_status():
    """Test getting claim status for different claims"""
    print("=" * 50)
    print("Testing Get Claim Status Endpoint")
    print("=" * 50)
    
    # Test with existing claims
    test_claims = ["98765", "98766", "98767"]
    
    for claim_id in test_claims:
        print(f"Getting status for claim: {claim_id}")
        response = requests.get(f"{BASE_URL}/claims", params={"claim_id": claim_id})
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            print(f"Response: {json.dumps(response.json(), indent=2)}")
        else:
            print(f"Error: {response.json()}")
        print()
    
    # Test with non-existent claim
    print("Testing with non-existent claim: 99999")
    response = requests.get(f"{BASE_URL}/claims", params={"claim_id": "99999"})
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_submit_claim():
    """Test submitting new claims"""
    print("=" * 50)
    print("Testing Submit Claim Endpoint")
    print("=" * 50)
    
    # Test claim 1: Valid claim
    claim_data_1 = {
        "policy_id": "POL-1001",
        "damage_description": "Front bumper damage from parking lot incident",
        "vehicle": "2022 Toyota Camry",
        "photos": ["front_damage_001.jpg", "front_damage_002.jpg"]
    }
    
    print("Submitting claim 1:")
    print(f"Request: {json.dumps(claim_data_1, indent=2)}")
    response = requests.post(f"{BASE_URL}/claims", json=claim_data_1)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 201:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.json()}")
    print()
    
    # Test claim 2: Valid claim without photos
    claim_data_2 = {
        "policy_id": "POL-1002",
        "damage_description": "Windshield crack from road debris",
        "vehicle": "2021 Honda Civic"
    }
    
    print("Submitting claim 2:")
    print(f"Request: {json.dumps(claim_data_2, indent=2)}")
    response = requests.post(f"{BASE_URL}/claims", json=claim_data_2)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 201:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.json()}")
    print()
    
    # Test claim 3: Invalid policy ID
    claim_data_3 = {
        "policy_id": "POL-9999",
        "damage_description": "Test claim with invalid policy",
        "vehicle": "Test Vehicle"
    }
    
    print("Submitting claim 3 (invalid policy):")
    print(f"Request: {json.dumps(claim_data_3, indent=2)}")
    response = requests.post(f"{BASE_URL}/claims", json=claim_data_3)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_calculate_premium():
    """Test premium calculation for different scenarios"""
    print("=" * 50)
    print("Testing Premium Calculation Endpoint")
    print("=" * 50)
    
    # Test case 1: Valid coverage increase
    premium_request_1 = {
        "policy_id": "POL-1001",
        "current_coverage": 50000,
        "new_coverage": 80000
    }
    
    print("Premium calculation 1 (valid increase):")
    print(f"Request: {json.dumps(premium_request_1, indent=2)}")
    response = requests.post(f"{BASE_URL}/premium", json=premium_request_1)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.json()}")
    print()
    
    # Test case 2: Another valid coverage increase
    premium_request_2 = {
        "policy_id": "POL-1003",
        "current_coverage": 100000,
        "new_coverage": 150000
    }
    
    print("Premium calculation 2 (valid increase):")
    print(f"Request: {json.dumps(premium_request_2, indent=2)}")
    response = requests.post(f"{BASE_URL}/premium", json=premium_request_2)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.json()}")
    print()
    
    # Test case 3: Invalid coverage decrease
    premium_request_3 = {
        "policy_id": "POL-1001",
        "current_coverage": 50000,
        "new_coverage": 30000
    }
    
    print("Premium calculation 3 (invalid decrease):")
    print(f"Request: {json.dumps(premium_request_3, indent=2)}")
    response = requests.post(f"{BASE_URL}/premium", json=premium_request_3)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()
    
    # Test case 4: Same coverage (invalid)
    premium_request_4 = {
        "policy_id": "POL-1001",
        "current_coverage": 50000,
        "new_coverage": 50000
    }
    
    print("Premium calculation 4 (same coverage):")
    print(f"Request: {json.dumps(premium_request_4, indent=2)}")
    response = requests.post(f"{BASE_URL}/premium", json=premium_request_4)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()
    
    # Test case 5: Non-existent policy
    premium_request_5 = {
        "policy_id": "POL-9999",
        "current_coverage": 50000,
        "new_coverage": 80000
    }
    
    print("Premium calculation 5 (non-existent policy):")
    print(f"Request: {json.dumps(premium_request_5, indent=2)}")
    response = requests.post(f"{BASE_URL}/premium", json=premium_request_5)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def main():
    """Run all tests"""
    print("Insurance Service API - Comprehensive Test Suite")
    print("=" * 60)
    print(f"Testing API at: {BASE_URL}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    try:
        # Run all tests
        test_health_check()
        test_root_endpoint()
        test_get_policy_details()
        test_get_claim_status()
        test_submit_claim()
        test_calculate_premium()
        
        print("=" * 60)
        print("All tests completed!")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect to the API server!")
        print("Please make sure the server is running on http://localhost:8000")
        print("Run: python insurance_api.py")
    except Exception as e:
        print(f"ERROR: An unexpected error occurred: {e}")

if __name__ == "__main__":
    main() 