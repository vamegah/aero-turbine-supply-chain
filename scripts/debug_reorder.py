from datetime import datetime
from tests.unit.added_root_tests.test_inventory_model import make_recommendation

rec = make_recommendation(expected_delivery_date=None)
print("recommended_order_date:", rec.recommended_order_date.isoformat())
print("expected_delivery_date:", rec.expected_delivery_date.isoformat())
print("lead_time_days:", rec.lead_time_days)
print("diff days:", (rec.expected_delivery_date - rec.recommended_order_date).days)
print(
    "diff seconds:",
    (rec.expected_delivery_date - rec.recommended_order_date).total_seconds(),
)
print("types:", type(rec.recommended_order_date), type(rec.expected_delivery_date))
print("generated_at:", getattr(rec, "generated_at", None))
print("\nACTION PLAN:")
print(rec.get_action_plan())
