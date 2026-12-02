from ai.decision_engine import DecisionEngine

def test_high_event_requires_alarm():
    event = {
        "event_type": "possible_fall",
        "severity": "HIGH",
        "confidence": 0.9,
        "description": "test"
    }
    result = DecisionEngine().evaluate([event])[0]
    assert result["requires_alarm"] is True

def test_medium_event_does_not_require_alarm():
    event = {
        "event_type": "prolonged_inactivity",
        "severity": "MEDIUM",
        "confidence": 0.8,
        "description": "test"
    }
    result = DecisionEngine().evaluate([event])[0]
    assert result["requires_alarm"] is False
