#!/usr/bin/env python3
"""
Simple API Client Functions for Insurance Service API
Easy-to-use functions for calling API endpoints
"""

import requests
import json

# Configuration
BASE_URL = "http://localhost:8000"
HEADERS = {"Content-Type": "application/json"}

def health_check():
    """Check if the API server is healthy"""
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        return response.status_code == 200, response.json() if response.status_code == 200 else None
    except:
        return False, None

def get_policy(user_id: str):
    """Get policy details for a user"""
    try:
        response = requests.get(f"{BASE_URL}/policy_details", params={"user_id": user_id})
        return response.status_code == 200, response.json() if response.status_code == 200 else response.json()
    except Exception as e:
        return False, {"error": str(e)}

def get_claim(claim_id: str):
    """Get claim status by ID"""
    try:
        response = requests.get(f"{BASE_URL}/claims", params={"claim_id": claim_id})
        return response.status_code == 200, response.json() if response.status_code == 200 else response.json()
    except Exception as e:
        return False, {"error": str(e)}

def create_claim(policy_id: str, damage_description: str, vehicle: str, photos: list = None):
    """Submit a new claim"""
    claim_data = {
        "policy_id": policy_id,
        "damage_description": damage_description,
        "vehicle": vehicle
    }
    
    if photos:
        claim_data["photos"] = photos
    
    try:
        response = requests.post(f"{BASE_URL}/claims", json=claim_data, headers=HEADERS)
        return response.status_code == 201, response.json() if response.status_code == 201 else response.json()
    except Exception as e:
        return False, {"error": str(e)}

def calculate_premium(policy_id: str, current_coverage: float, new_coverage: float):
    """Calculate new premium for coverage increase"""
    premium_data = {
        "policy_id": policy_id,
        "current_coverage": current_coverage,
        "new_coverage": new_coverage
    }
    
    try:
        response = requests.post(f"{BASE_URL}/premium", json=premium_data, headers=HEADERS)
        return response.status_code == 200, response.json() if response.status_code == 200 else response.json()
    except Exception as e:
        return False, {"error": str(e)}

def get_api_info():
    """Get API information"""
    try:
        response = requests.get(f"{BASE_URL}/")
        return response.status_code == 200, response.json() if response.status_code == 200 else response.json()
    except Exception as e:
        return False, {"error": str(e)}

# Example usage functions
def example_usage():
    """Example of how to use the API client functions"""
    print("🚗 Insurance API Client - Example Usage")
    print("=" * 50)
    
    # Check if server is running
    is_healthy, health_data = health_check()
    if not is_healthy:
        print("❌ API server is not running. Start with: python insurance_api.py")
        return
    
    print("✅ API server is running!")
    print(f"📊 Health: {health_data}")
    print()
    
    # Get policy details
    print("🔍 Getting policy for USER-001...")
    success, policy = get_policy("USER-001")
    if success:
        print(f"✅ Policy: {json.dumps(policy, indent=2)}")
    else:
        print(f"❌ Error: {policy}")
    print()
    
    # Get claim status
    print("🔍 Getting claim status for 98765...")
    success, claim = get_claim("98765")
    if success:
        print(f"✅ Claim: {json.dumps(claim, indent=2)}")
    else:
        print(f"❌ Error: {claim}")
    print()
    
    # Submit a new claim
    print("🔍 Submitting new claim...")
    success, new_claim = create_claim(
        policy_id="POL-1001",
        damage_description="Test damage from demo",
        vehicle="2022 Toyota Camry",
        photos=["demo_photo.jpg"]
    )
    if success:
        print(f"✅ New claim: {json.dumps(new_claim, indent=2)}")
    else:
        print(f"❌ Error: {new_claim}")
    print()
    
    # Calculate premium
    print("🔍 Calculating premium increase...")
    success, premium = calculate_premium("POL-1001", 50000, 80000)
    if success:
        print(f"✅ Premium calculation: {json.dumps(premium, indent=2)}")
    else:
        print(f"❌ Error: {premium}")
    print()
    
    print("🎉 Example usage completed!")

if __name__ == "__main__":
    example_usage() 