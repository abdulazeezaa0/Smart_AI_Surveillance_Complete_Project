import time
from .siren import Siren
from ai.config import ALERT_COOLDOWN_SECONDS

class AlertManager:
    def __init__(self):
        self.siren = Siren()
        self.last_alert = {}

    def trigger(self, event):
        event_type = event["event_type"]
        now = time.time()
        last = self.last_alert.get(event_type, 0)

        if now - last < ALERT_COOLDOWN_SECONDS:
            return False

        self.last_alert[event_type] = now
        print(f"🚨 ALERT: {event['description']}")
        self.siren.play()
        return True
