# Car Insurance Service API

A FastAPI-based REST API for car insurance services including policy details, claims management, and premium calculation.

## Features

- **Policy Details**: Retrieve active policy information for users
- **Claims Management**: Submit new claims and check claim status
- **Premium Calculation**: Calculate new premiums for coverage increases
- **Input Validation**: Comprehensive validation with Pydantic models
- **Error Handling**: Proper HTTP status codes and error messages
- **Sample Data**: 3 sample policies and 3 sample claims for testing

## API Endpoints

### 1. Policy Details
- **GET** `/policy_details?user_id={user_id}`
- Returns policy details for a specific user
- Response includes: plan, collision coverage, roadside assistance, deductible

### 2. Claims
- **GET** `/claims?claim_id={claim_id}`
- Returns status of a specific claim
- **POST** `/claims`
- Submit a new claim with policy ID, damage description, and vehicle details

### 3. Premium Calculation
- **POST** `/premium`
- Calculate new premium for coverage increases
- Validates that new coverage > current coverage

### 4. Health & Info
- **GET** `/health` - Health check endpoint
- **GET** `/` - API information and available endpoints

## Sample Data

### Sample Policies
1. **POL-1001** (USER-001): Gold Plan - $50,000 coverage, $500 deductible
2. **POL-1002** (USER-002): Silver Plan - $30,000 coverage, $750 deductible  
3. **POL-1003** (USER-003): Platinum Plan - $100,000 coverage, $250 deductible

### Sample Claims
1. **98765**: In Review - Rear-end collision (POL-1001)
2. **98766**: Approved - Side impact (POL-1002)
3. **98767**: Submitted - Hail damage (POL-1003)

## Installation & Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the API Server
```bash
python insurance_api.py
```

The API will be available at: http://localhost:8000

### 3. Access API Documentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Testing the API

### Run the Test Suite
```bash
python test_api.py
```

This will test all endpoints with various scenarios including:
- Valid requests
- Invalid requests (error handling)
- Edge cases
- Non-existent resources

### Manual Testing Examples

#### Get Policy Details
```bash
curl "http://localhost:8000/policy_details?user_id=USER-001"
```

#### Submit a Claim
```bash
curl -X POST "http://localhost:8000/claims" \
  -H "Content-Type: application/json" \
  -d '{
    "policy_id": "POL-1001",
    "damage_description": "Front bumper damage",
    "vehicle": "2022 Toyota Camry",
    "photos": ["damage_001.jpg"]
  }'
```

#### Calculate Premium
```bash
curl -X POST "http://localhost:8000/premium" \
  -H "Content-Type: application/json" \
  -d '{
    "policy_id": "POL-1001",
    "current_coverage": 50000,
    "new_coverage": 80000
  }'
```

## API Response Examples

### Successful Policy Details Response
```json
{
  "plan": "Gold",
  "collision_coverage": 50000,
  "roadside_assistance": true,
  "deductible": 500
}
```

### Successful Claim Submission Response
```json
{
  "claim_id": "A1B2C3D4",
  "message": "Claim submitted successfully."
}
```

### Successful Premium Calculation Response
```json
{
  "policy_id": "POL-1001",
  "current_premium": 500.0,
  "new_premium": 800.0
}
```

### Error Response Example
```json
{
  "error": "new_coverage must be greater than current_coverage"
}
```

## Validation Rules

- **Premium Calculation**: New coverage must be greater than current coverage
- **Policy ID**: Must exist in the system for claims and premium calculations
- **Required Fields**: All required fields must be provided for claim submission
- **User ID**: Must exist for policy details retrieval

## Error Handling

The API returns appropriate HTTP status codes:
- **200**: Success
- **201**: Created (new claim)
- **400**: Bad Request (validation errors)
- **404**: Not Found (resource doesn't exist)
- **500**: Internal Server Error

## Development

### Project Structure
```
├── insurance_api.py      # Main FastAPI application
├── test_api.py          # Comprehensive test suite
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

### Adding New Features
1. Define Pydantic models in the schemas section
2. Add new endpoints with proper decorators
3. Update sample data if needed
4. Add tests to the test suite
5. Update this README

## Technologies Used

- **FastAPI**: Modern, fast web framework for building APIs
- **Pydantic**: Data validation using Python type annotations
- **Uvicorn**: ASGI server for running FastAPI applications
- **Python 3.8+**: Modern Python features and async/await support

## License

This project is for educational and demonstration purposes. 