from .config import ZONE_X1, ZONE_Y1, ZONE_X2, ZONE_Y2

class RestrictedZone:
    def __init__(self):
        self.normalized = (ZONE_X1, ZONE_Y1, ZONE_X2, ZONE_Y2)

    def pixels(self, width, height):
        x1, y1, x2, y2 = self.normalized
        return int(x1 * width), int(y1 * height), int(x2 * width), int(y2 * height)

    def contains(self, center, width, height):
        x1, y1, x2, y2 = self.pixels(width, height)
        x, y = center
        return x1 <= x <= x2 and y1 <= y <= y2
