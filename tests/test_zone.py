from ai.zone_detection import RestrictedZone

def test_zone_contains_center():
    zone = RestrictedZone()
    assert zone.contains((800, 300), 1000, 600) is True
