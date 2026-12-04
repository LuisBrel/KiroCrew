"""Tests for Venture recurring costs & subscriptions ledger."""
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from records.finance import ScenarioError, calculate_subscriptions, parse_saved_subscriptions


def test_subscriptions_calculation_with_student_discount_and_annual():
    inputs = {
        "name": "Infra & Subscriptions",
        "currency": "USD",
        "items": [
            {
                "service": "AWS Route 53 Hosted Zone",
                "billing_cycle": "monthly",
                "standard_cost": "0.50",
                "actual_cost": "0.50",
                "status": "active",
                "discount_note": "fixed DNS zone",
                "renewal_date": "monthly",
            },
            {
                "service": "luismachado.dev Domain",
                "billing_cycle": "annual",
                "standard_cost": "17.00",
                "actual_cost": "17.00",
                "status": "active",
                "discount_note": "auto-renew",
                "renewal_date": "2027-12-03",
            },
            {
                "service": "Google AI / Gemini Student Deal",
                "billing_cycle": "monthly",
                "standard_cost": "19.99",
                "actual_cost": "0.00",
                "status": "active",
                "discount_note": "student discount",
                "renewal_date": "unknown",
            },
            {
                "service": "Paused Tool",
                "billing_cycle": "monthly",
                "standard_cost": "20.00",
                "actual_cost": "20.00",
                "status": "paused",
                "discount_note": "paused",
                "renewal_date": "unknown",
            },
        ],
        "notes": ["Owner-entered ledger"],
    }
    res = calculate_subscriptions(inputs)
    assert res["schema"] == "venture.finance-subscriptions.v1"
    assert res["classification"] == "owner-entered-ledger-not-bank-actuals"
    assert res["monthly_actual_total"] == "1.92"  # 0.50 + 17/12 (1.4166...) + 0.00
    assert res["monthly_savings"] == "19.99"
    assert res["active_count"] == 3
    assert res["limited_count"] == 0
    assert res["financial_commitment_authorized"] is False

    roundtrip = parse_saved_subscriptions(json.dumps(res))
    assert roundtrip == res


def test_subscriptions_rejects_tampered_totals():
    res = calculate_subscriptions({
        "name": "Test",
        "currency": "EUR",
        "items": [{
            "service": "Route 53",
            "billing_cycle": "monthly",
            "standard_cost": "1.00",
            "actual_cost": "0.50",
            "status": "limited",
            "discount_note": "promo",
            "renewal_date": "unknown",
        }],
        "notes": [],
    })
    res["monthly_actual_total"] = "0.00"
    with pytest.raises(ScenarioError):
        parse_saved_subscriptions(json.dumps(res))
