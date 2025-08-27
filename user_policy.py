# pip install sqlalchemy langchain langchain-community

from dataclasses import dataclass
from datetime import datetime, date, timezone
from typing import Optional, Dict, Any, List
import re

from sqlalchemy import (
    create_engine, text, MetaData, Table, Column,
    String, DateTime, Date, JSON, Enum
)
from sqlalchemy.pool import StaticPool

# --- 1) In-memory SQLite engine that survives across connections ---
# Using StaticPool keeps a single connection so ":memory:" persists.
engine = create_engine(
    "sqlite://",  # not "sqlite:///:memory:" when using StaticPool
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    future=True,
)

metadata = MetaData()

# --- 2) Minimal, production-minded tables (no sensitive over-collection) ---

# Users: only what you need to resolve identity and contact.
users = Table(
    "users", metadata,
    Column("user_id", String, primary_key=True),             # UUID string
    Column("auth_sub", String, nullable=False, unique=True), # OIDC subject/external id
    Column("full_name", String, nullable=False),
    Column("email", String, nullable=False, unique=True),
    Column("phone_e164", String, nullable=True, unique=True),
    Column("kyc_status", String, nullable=False, default="unverified"),  # unverified|verified|blocked
    Column("created_at", DateTime, nullable=False),
    Column("updated_at", DateTime, nullable=False),
)

# Policies: authoritative policy facts (NOT in vectors)
policies = Table(
    "policies", metadata,
    Column("policy_id", String, primary_key=True),   # UUID string
    Column("customer_id", String, nullable=False),   # FK -> users.user_id
    Column("policy_number", String, nullable=False, unique=True),
    Column("policy_form_id", String, nullable=False), # e.g., "MOTOR-COMP-v7"
    Column("plan", String, nullable=False),           # Gold/Silver/…
    Column("effective_from", Date, nullable=False),
    Column("effective_to", Date, nullable=False),
    Column("status", String, nullable=False),         # Active|Expired|Cancelled|Lapse-Pending
    Column("vehicle_json", JSON, nullable=True),      # {"make":"Honda","model":"City","year":2022}
    Column("coverages_json", JSON, nullable=True),    # [{"code":"collision","limit":50000}]
    Column("add_ons_json", JSON, nullable=True),      # ["roadside_assistance"]
    Column("deductible", String, nullable=True),      # "500" (store as text -> currency-safe handling elsewhere)
    Column("premium_minor_units", String, nullable=True), # "259900" = 2599.00 in cents
)

metadata.create_all(engine)

# --- 3) Seed sample data ---
now = datetime.now(timezone.utc)
with engine.begin() as conn:
    conn.execute(users.insert(), [
        {
            "user_id": "u-111",
            "auth_sub": "auth|abc123",
            "full_name": "Deepak Singh",
            "email": "deepak@example.com",
            "phone_e164": "+919999999999",
            "kyc_status": "verified",
            "created_at": now,
            "updated_at": now,
        }
    ])
    conn.execute(policies.insert(), [
        {
            "policy_id": "p-100",
            "customer_id": "u-111",
            "policy_number": "PCAR-2025-0001",
            "policy_form_id": "MOTOR-COMP-v7",
            "plan": "Gold",
            "effective_from": date(2025, 4, 1),
            "effective_to": date(2026, 3, 31),
            "status": "Active",
            "vehicle_json": {"make": "Hyundai", "model": "i20", "year": 2023},
            "coverages_json": [{"code": "collision", "limit": 50000}],
            "add_ons_json": ["roadside_assistance"],
            "deductible": "500",
            "premium_minor_units": "259900",
        }
    ])

# --- 4) Safe fetch helpers (tool-call targets) ---
def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    with engine.begin() as conn:
        row = conn.execute(
            text("""
                SELECT user_id, auth_sub, full_name, email, phone_e164, kyc_status,
                       created_at, updated_at
                FROM users
                WHERE email = :email
            """),
            {"email": email}
        ).mappings().first()
        return dict(row) if row else None

def get_current_policy_for_user(user_id: str) -> Optional[Dict[str, Any]]:
    with engine.begin() as conn:
        row = conn.execute(
            text("""
                SELECT *
                FROM policies
                WHERE customer_id = :uid
                  AND status IN ('Active','Lapse-Pending')
                ORDER BY date(effective_from) DESC
                LIMIT 1
            """),
            {"uid": user_id}
        ).mappings().first()
        return dict(row) if row else None

# Example usage (would be inside your tool/agent call):
user = get_user_by_email("deepak@example.com")
policy = get_current_policy_for_user(user["user_id"]) if user else None
print("User:", user)
print("Current policy:", policy)

# --- 5) Hooking this into LangChain (SQLDatabase) ---
# This allows an agent/chain to introspect schema & run SQL (for demos/tests).
from langchain_community.utilities import SQLDatabase
db = SQLDatabase(engine)  # engine is our in-memory DB

# (Optional) If you want NL-to-SQL with an LLM:
from langchain_openai import ChatOpenAI
from langchain.chains import create_sql_query_chain

def extract_sql_from_markdown(response: str) -> str:
    """Extract SQL query from markdown response, removing code blocks and language tags."""
    # Remove "SQLQuery:" prefix if present
    sql = re.sub(r'^SQLQuery:\s*', '', response)
    
    # Remove markdown code blocks
    sql = re.sub(r'```sql\s*', '', sql)
    sql = re.sub(r'```\s*$', '', sql)
    # Also handle cases where there might be no language tag
    sql = re.sub(r'```\s*', '', sql)
    
    return sql.strip()

llm = ChatOpenAI(model="gpt-4o-mini")  # or your preferred model
generate_sql = create_sql_query_chain(llm, db)
sql_response = generate_sql.invoke({"question": "What is my current car policy?"})

# Extract the actual SQL query from the markdown response
sql_query = extract_sql_from_markdown(sql_response)
print("Generated SQL:", sql_query)

# Execute the cleaned SQL query
try:
    answer = db.run(sql_query)
    print("Query result:", answer)
except Exception as e:
    print(f"Error executing SQL: {e}")
    print("Raw SQL response was:", sql_response)
