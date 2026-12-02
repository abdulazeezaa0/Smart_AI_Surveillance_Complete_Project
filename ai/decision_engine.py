SEVERITY_SCORE = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
    "CRITICAL": 4,
}

class DecisionEngine:
    def evaluate(self, raw_events):
        final_events = []

        for event in raw_events:
            severity = event.get("severity", "LOW")
            if severity not in SEVERITY_SCORE:
                severity = "LOW"

            event = dict(event)
            event["severity"] = severity
            event["status"] = "CONFIRMED"
            event["requires_alarm"] = severity in {"HIGH", "CRITICAL"}
            final_events.append(event)

        return final_events
