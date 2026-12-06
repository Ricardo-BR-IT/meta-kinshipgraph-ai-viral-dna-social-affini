import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "user_id": "fb_user_882910",
        "target_friend_id": "fb_user_992012",
        "affinity_depth_level": 3,
        "crono_coins_balance": 550,
        "is_vip_subscriber": True,
        "currency_code": "BRL"
    }

def test_calculate_kinship_probability_invariants(base_payload):
    """Verifies exact numeric and structural invariants for kinship calculation."""
    result = execute_action("calculate_kinship_probability", base_payload, {})
    
    assert result["action"] == "calculate_kinship_probability"
    assert result["status"] == "computed"
    assert isinstance(result["kinship_score"], float)
    assert 0.0 <= result["kinship_score"] <= 0.99
    assert "timestamp" in result

def test_secondary_actions_edge_cases():
    """Tests B2B edge cases for affinity reports and VIP badge purchases."""
    # Test VIP purchase success
    payload_vip = {"crono_coins_balance": 500}
    res_vip = execute_action("process_vip_badge_purchase", payload_vip, {})
    assert res_vip["success"] is True
    assert res_vip["remaining_balance"] == 0
    
    # Test VIP purchase failure (insufficient funds)
    res_fail = execute_action("process_vip_badge_purchase", {"crono_coins_balance": 499}, {})
    assert res_fail["success"] is False
    assert res_fail["reason"] == "insufficient_crono_coins"
    
    # Test Affinity Report generation
    res_report = execute_action("generate_affinity_report", {"user_id": "test_user_123"}, {})
    assert "pix_code" in res_report
    assert res_report["cost_brl"] == 15.50
    assert res_report["report_id"] is not None

def test_handle_webhook_logic():
    """Verifies webhook classification and successful handling."""
    payload = {"customer_id": "cust_999"}
    
    # Test valid event
    res = handle_webhook("orders/paid", payload, {})
    assert res["handled"] is True
    assert res["action"] == "unlock_premium_features"
    assert res["user_id"] == "cust_999"
    
    # Test unsupported event
    res_unsupported = handle_webhook("unknown_event", {}, {})
    assert res_unsupported["handled"] is False
    assert res_unsupported["reason"] == "unsupported_event"

def test_resilience_and_boundary_conditions():
    """Tests resilience against invalid inputs and boundary values."""
    # Invalid payload type
    with pytest.raises(ValueError, match="Invalid payload format"):
        execute_action("calculate_kinship_probability", "not_a_dict", {})
    
    # Unknown action
    res_unknown = execute_action("invalid_action_name", {}, {})
    assert res_unknown["handled"] is False
    assert res_unknown["status"] == "unknown_action"
    
    # Zero balance edge case
    res_zero = execute_action("process_vip_badge_purchase", {"crono_coins_balance": 0}, {})
    assert res_zero["success"] is False
    
    # Deep recursion/depth boundary
    payload_deep = {
        "user_id": "a", 
        "target_friend_id": "b", 
        "affinity_depth_level": 999999
    }
    res_deep = execute_action("calculate_kinship_probability", payload_deep, {})
    assert 0.0 <= res_deep["kinship_score"] <= 0.99

def test_webhook_payment_failed():
    """Verifies specific logic for payment failure webhooks."""
    res = handle_webhook("payment_failed", {}, {})
    assert res["handled"] is True
    assert res["action"] == "notify_user_retry"
    assert res["severity"] == "high"