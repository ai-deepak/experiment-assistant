from fastapi import FastAPI, HTTPException, Query, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import date, datetime
import uuid
from enum import Enum

# Initialize FastAPI app
app = FastAPI(
    title="Insurance Service API",
    version="1.0.0",
    description="Minimal REST API for policy details, claims (create + fetch), and premium calculation."
)

# Enums
class ClaimStatusEnum(str, Enum):
    SUBMITTED = "Submitted"
    IN_REVIEW = "In Review"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    CLOSED = "Closed"
    MORE_INFO_REQUIRED = "More Info Required"

class PlanType(str, Enum):
    SILVER = "Silver"
    GOLD = "Gold"
    PLATINUM = "Platinum"

# Pydantic Models
class PolicyDetails(BaseModel):
    plan: str
    collision_coverage: int
    roadside_assistance: bool
    deductible: int

class ClaimStatusResponse(BaseModel):
    claim_id: str
    status: ClaimStatusEnum
    last_updated: str

class ClaimSubmissionRequest(BaseModel):
    policy_id: str
    damage_description: str
    vehicle: str
    photos: Optional[List[str]] = None

class ClaimSubmissionResponse(BaseModel):
    claim_id: str
    message: str

class PremiumRequest(BaseModel):
    policy_id: str
    current_coverage: float
    new_coverage: float
    
    @field_validator('new_coverage')
    @classmethod
    def validate_new_coverage(cls, v, info):
        if 'current_coverage' in info.data and v <= info.data['current_coverage']:
            raise ValueError('new_coverage must be greater than current_coverage')
        return v

class PremiumResponse(BaseModel):
    policy_id: str
    current_premium: float
    new_premium: float

class Error(BaseModel):
    error: str

# Sample Data - In-memory storage
sample_policies = {
    "POL-1001": {
        "user_id": "USER-001",
        "plan": "Gold",
        "collision_coverage": 50000,
        "roadside_assistance": True,
        "deductible": 500,
        "premium": 500.0
    },
    "POL-1002": {
        "user_id": "USER-002", 
        "plan": "Silver",
        "collision_coverage": 30000,
        "roadside_assistance": False,
        "deductible": 750,
        "premium": 350.0
    },
    "POL-1003": {
        "user_id": "USER-003",
        "plan": "Platinum",
        "collision_coverage": 100000,
        "roadside_assistance": True,
        "deductible": 250,
        "premium": 800.0
    }
}

sample_claims = {
    "98765": {
        "claim_id": "98765",
        "policy_id": "POL-1001",
        "status": ClaimStatusEnum.IN_REVIEW,
        "last_updated": "2024-12-01",
        "damage_description": "Rear-end collision at traffic light",
        "vehicle": "2022 Toyota Camry"
    },
    "98766": {
        "claim_id": "98766", 
        "policy_id": "POL-1002",
        "status": ClaimStatusEnum.APPROVED,
        "last_updated": "2024-11-28",
        "damage_description": "Side impact from parking lot incident",
        "vehicle": "2021 Honda Civic"
    },
    "98767": {
        "claim_id": "98767",
        "policy_id": "POL-1003", 
        "status": ClaimStatusEnum.SUBMITTED,
        "last_updated": "2024-12-02",
        "damage_description": "Hail damage to roof and hood",
        "vehicle": "2023 BMW X5"
    }
}

# Helper functions
def get_policy_by_user_id(user_id: str):
    """Get policy details by user ID"""
    for policy_id, policy in sample_policies.items():
        if policy["user_id"] == user_id:
            return policy_id, policy
    return None, None

def calculate_new_premium(current_coverage: float, new_coverage: float, current_premium: float):
    """Calculate new premium based on coverage increase"""
    # Simple linear calculation: premium increases proportionally with coverage
    coverage_ratio = new_coverage / current_coverage
    new_premium = current_premium * coverage_ratio
    return round(new_premium, 2)

# API Endpoints

@app.get("/policy_details", response_model=PolicyDetails)
async def get_policy_details(user_id: str = Query(..., description="User ID to get policy for")):
    """
    Get a user's policy details
    Returns the active policy for a given user.
    """
    policy_id, policy = get_policy_by_user_id(user_id)
    
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found for user")
    
    return PolicyDetails(
        plan=policy["plan"],
        collision_coverage=policy["collision_coverage"],
        roadside_assistance=policy["roadside_assistance"],
        deductible=policy["deductible"]
    )

@app.get("/claims", response_model=ClaimStatusResponse)
async def get_claim_status(claim_id: str = Query(..., description="Claim ID to get status for")):
    """
    Get claim status by ID
    """
    if claim_id not in sample_claims:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    claim = sample_claims[claim_id]
    return ClaimStatusResponse(
        claim_id=claim["claim_id"],
        status=claim["status"],
        last_updated=claim["last_updated"]
    )

@app.post("/claims", response_model=ClaimSubmissionResponse, status_code=201)
async def submit_claim(claim_request: ClaimSubmissionRequest):
    """
    Submit a new claim
    Create a claim. Requires policy_id, damage_description, vehicle; photos are optional.
    """
    # Validate policy exists
    if claim_request.policy_id not in sample_policies:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    # Generate new claim ID
    new_claim_id = str(uuid.uuid4())[:8].upper()
    
    # Create new claim
    new_claim = {
        "claim_id": new_claim_id,
        "policy_id": claim_request.policy_id,
        "status": ClaimStatusEnum.SUBMITTED,
        "last_updated": date.today().isoformat(),
        "damage_description": claim_request.damage_description,
        "vehicle": claim_request.vehicle,
        "photos": claim_request.photos or []
    }
    
    # Store the claim
    sample_claims[new_claim_id] = new_claim
    
    return ClaimSubmissionResponse(
        claim_id=new_claim_id,
        message="Claim submitted successfully."
    )

@app.post("/premium", response_model=PremiumResponse)
async def calculate_premium(premium_request: PremiumRequest):
    """
    Calculate premium for coverage increase
    Validates that new_coverage > current_coverage and returns current and new premium.
    """
    # Validate policy exists
    if premium_request.policy_id not in sample_policies:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    policy = sample_policies[premium_request.policy_id]
    current_premium = policy["premium"]
    
    # Calculate new premium
    new_premium = calculate_new_premium(
        premium_request.current_coverage,
        premium_request.new_coverage,
        current_premium
    )
    
    return PremiumResponse(
        policy_id=premium_request.policy_id,
        current_premium=current_premium,
        new_premium=new_premium
    )

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail}
    )

@app.exception_handler(ValueError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={"error": str(exc)}
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Insurance Service API",
        "version": "1.0.0",
        "endpoints": [
            "GET /policy_details?user_id={user_id}",
            "GET /claims?claim_id={claim_id}",
            "POST /claims",
            "POST /premium",
            "GET /health"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 