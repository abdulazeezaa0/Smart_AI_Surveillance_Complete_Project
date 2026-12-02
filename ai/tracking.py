import math

class CentroidTracker:
    """Small, human-readable tracker for an academic demo."""

    def __init__(self, max_distance=90, max_missing=15):
        self.next_id = 1
        self.objects = {}
        self.missing = {}
        self.max_distance = max_distance
        self.max_missing = max_missing

    @staticmethod
    def center(box):
        x1, y1, x2, y2 = box
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    def update(self, detections):
        people = [d for d in detections if d["class_name"] == "person"]
        centers = [self.center(d["box"]) for d in people]
        assigned = set()
        updated = {}

        for object_id, old_center in self.objects.items():
            best_index = None
            best_distance = self.max_distance

            for i, center in enumerate(centers):
                if i in assigned:
                    continue
                distance = math.dist(old_center, center)
                if distance < best_distance:
                    best_distance = distance
                    best_index = i

            if best_index is not None:
                updated[object_id] = centers[best_index]
                people[best_index]["track_id"] = object_id
                assigned.add(best_index)
                self.missing[object_id] = 0
            else:
                self.missing[object_id] = self.missing.get(object_id, 0) + 1

        for i, center in enumerate(centers):
            if i not in assigned:
                object_id = self.next_id
                self.next_id += 1
                updated[object_id] = center
                self.missing[object_id] = 0
                people[i]["track_id"] = object_id

        self.objects = {
            object_id: center
            for object_id, center in updated.items()
            if self.missing.get(object_id, 0) <= self.max_missing
        }

        return people
