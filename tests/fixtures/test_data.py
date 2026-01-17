"""
Test data fixtures for supply chain system
"""

from datetime import datetime, timedelta

# Sample BOM Data
SAMPLE_BOM = {
    "product_id": "AT-2024-TURBINE-001",
    "product_name": "High-Pressure Turbine Blade",
    "components": [
        {
            "component_id": "COMP-001",
            "name": "Nickel Alloy Blade",
            "quantity": 24,
            "specifications": {
                "material": "Inconel 718",
                "dimensions": "150x45x10mm",
                "tolerance": "±0.01mm",
            },
        },
        {
            "component_id": "COMP-002",
            "name": "Titanium Fastener Set",
            "quantity": 120,
            "specifications": {
                "material": "Ti-6Al-4V",
                "grade": "Aircraft Grade",
                "coating": "Aluminum III",
            },
        },
    ],
    "total_components": 8,
    "required_by": datetime.now() + timedelta(days=30),
}

# Mock Azure configuration for tests
azure_config = {
    "azure_openai_endpoint": "https://mock-openai.azure.com/",
    "azure_openai_key": "mock-key",
    "azure_openai_deployment": "gpt-4",
    "azure_cosmos_endpoint": "https://mock-cosmos.documents.azure.com:443/",
    "azure_cosmos_key": "mock-cosmos-key",
}

# Sample Inventory Data
SAMPLE_INVENTORY = {
    "items": [
        {
            "item_id": "INV-001",
            "component_id": "COMP-001",
            "quantity_available": 150,
            "quantity_reserved": 30,
            "location": "Warehouse A, Bin 45",
            "last_updated": datetime.now() - timedelta(days=1),
            "minimum_stock": 50,
            "lead_time_days": 14,
        },
        {
            "item_id": "INV-002",
            "component_id": "COMP-002",
            "quantity_available": 800,
            "quantity_reserved": 200,
            "location": "Warehouse B, Bin 12",
            "last_updated": datetime.now() - timedelta(hours=6),
            "minimum_stock": 100,
            "lead_time_days": 7,
        },
    ]
}

# Sample Supplier Data
SAMPLE_SUPPLIERS = {
    "suppliers": [
        {
            "supplier_id": "SUP-001",
            "name": "AeroMetals Inc.",
            "rating": 4.8,
            "delivery_reliability": 97.5,
            "quality_score": 96.2,
            "avg_response_time_hours": 2.5,
            "certifications": ["AS9100", "ISO 9001", "NADCAP"],
            "pricing": {"COMP-001": 2450.00, "COMP-002": 85.50},
        },
        {
            "supplier_id": "SUP-002",
            "name": "Precision Components Ltd.",
            "rating": 4.5,
            "delivery_reliability": 94.3,
            "quality_score": 95.8,
            "avg_response_time_hours": 4.2,
            "certifications": ["AS9100", "ISO 9001"],
            "pricing": {"COMP-001": 2380.00, "COMP-002": 79.90},
        },
    ]
}

# Sample Purchase Order Data
SAMPLE_PURCHASE_ORDER = {
    "po_id": "PO-2024-001",
    "supplier_id": "SUP-001",
    "supplier_name": "AeroMetals Inc.",
    "items": [
        {
            "component_id": "COMP-001",
            "name": "Nickel Alloy Blade",
            "quantity": 24,
            "unit_price": 2450.00,
            "total_price": 58800.00,
            "delivery_date": datetime.now() + timedelta(days=14),
        }
    ],
    "total_amount": 58800.00,
    "status": "pending",
    "created_at": datetime.now(),
    "required_by": datetime.now() + timedelta(days=30),
}

# Workflow Test Data
WORKFLOW_TEST_CASES = [
    {
        "test_id": "WF-001",
        "product_spec": {
            "name": "Turbine Blade Assembly",
            "model": "TB-789",
            "quantity": 10,
            "priority": "high",
        },
        "expected_components": 8,
        "expected_suppliers": 2,
    },
    {
        "test_id": "WF-002",
        "product_spec": {
            "name": "Compressor Disk",
            "model": "CD-456",
            "quantity": 5,
            "priority": "medium",
        },
        "expected_components": 12,
        "expected_suppliers": 3,
    },
]

# Mock LLM Responses
MOCK_LLM_RESPONSES = {
    "bom_generation": """
Based on the product specifications for a High-Pressure Turbine Blade,
I've identified the following components:

1. Nickel Alloy Blades (24 units)
2. Titanium Fasteners (120 units)
3. Ceramic Coating Material (15kg)
4. Cooling Holes Drilling Services
5. Quality Inspection Certification

Each component meets aerospace standards AS9100.
""",
    "supplier_analysis": """
Supplier Analysis Results:

1. AeroMetals Inc. - Score: 94/100
    - Strengths: Best delivery reliability, NADCAP certified
    - Weaknesses: 15% higher cost

2. Precision Components - Score: 88/100
    - Strengths: Competitive pricing
    - Weaknesses: Longer lead times

Recommendation: AeroMetals Inc. for critical components
""",
    "inventory_check": """
Inventory Status Report:

Available Stock:
- Nickel Alloy Blades: 150 units (30 reserved)
- Titanium Fasteners: 800 units (200 reserved)

Shortages Detected:
- Ceramic Coating Material: 0 units (15kg required)

Recommendations:
1. Use existing stock for blades and fasteners
2. Initiate purchase for ceramic coating
""",
}
