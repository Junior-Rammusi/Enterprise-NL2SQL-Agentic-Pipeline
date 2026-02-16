import re
import json

# Minimal schema example to demonstrate functionality
SCHEMA_HINT = """
### TABLE: sales_orders
Description: Records all customer transactions.

Columns:
- id (INT): Primary Key.
- order_date (DATE): When the order was placed.
- customer_name (VARCHAR): Name of the buyer.
- total_amount (NUMERIC): Total value of the order.
- status (VARCHAR): 'Pending', 'Shipped', or 'Cancelled'.
"""

def extract_sql(text: str) -> str:
    """Sanitizes LLM output to extract raw SQL code blocks."""
    t = text.strip()
    # Remove Markdown code fencing
    t = re.sub(r"^```(?:sql)?\s*|\s*```$", "", t, flags=re.IGNORECASE | re.DOTALL).strip()
    if ";" in t:
        t = t.split(";", 1)[0]
    return t.strip()

def safe_json_dumps(data, indent=2):
    """Utility for robust JSON serialization."""
    try:
        return json.dumps(data, indent=indent, ensure_ascii=False)
    except Exception:
        return str(data)

def get_schema_hint():
    """Returns the current database schema context."""
    return SCHEMA_HINT