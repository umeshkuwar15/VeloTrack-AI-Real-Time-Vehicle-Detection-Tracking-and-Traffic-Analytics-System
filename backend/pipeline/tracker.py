import numpy as np


def _iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _bbox_to_state(bbox):
    x1, y1, x2, y2 = bbox
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    return np.array([(x1 + x2) / 2.0, (y1 + y2) / 2.0, w, h, 0.0, 0.0], dtype=float)


def _state_to_bbox(state):
    cx, cy, w, h = state[:4]
    return [
        int(cx - w / 2.0),
        int(cy - h / 2.0),
        int(cx + w / 2.0),
        int(cy + h / 2.0),
    ]


class _Track:
    _next_id = 1

    def __init__(self, detection):
        self.id = _Track._next_id
        _Track._next_id += 1
        self.state = _bbox_to_state(detection["bbox"])
        self.bbox = detection["bbox"]
        self.vehicle_type = detection["vehicle_type"]
        self.score = detection["score"]
        self.color = None
        self.misses = 0
        self.hits = 1
        self.side = None
        self.centroid = (int(self.state[0]), int(self.state[1]))

    def predict(self):
        self.state[0] += self.state[4]
        self.state[1] += self.state[5]
        self.bbox = _state_to_bbox(self.state)
        self.centroid = (int(self.state[0]), int(self.state[1]))
        self.misses += 1

    def update(self, detection):
        new_state = _bbox_to_state(detection["bbox"])
        self.state[4] = new_state[0] - self.state[0]
        self.state[5] = new_state[1] - self.state[1]
        self.state[0:4] = new_state[0:4]
        self.bbox = detection["bbox"]
        self.vehicle_type = detection["vehicle_type"]
        self.score = detection["score"]
        self.centroid = (int(self.state[0]), int(self.state[1]))
        self.misses = 0
        self.hits += 1


class SortTracker:
    """CPU SORT-style tracker using IoU matching and constant-velocity motion."""

    def __init__(self, iou_threshold=0.3, max_age=40):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.tracks = []

    def reset(self):
        self.tracks = []
        _Track._next_id = 1

    def update(self, detections):
        for track in self.tracks:
            track.predict()

        unmatched_tracks = set(range(len(self.tracks)))
        unmatched_dets = set(range(len(detections)))
        pairs = []
        for t_idx, track in enumerate(self.tracks):
            for d_idx, det in enumerate(detections):
                pairs.append((_iou(track.bbox, det["bbox"]), t_idx, d_idx))
        pairs.sort(reverse=True)

        used_t, used_d = set(), set()
        for iou, t_idx, d_idx in pairs:
            if iou < self.iou_threshold:
                break
            if t_idx in used_t or d_idx in used_d:
                continue
            self.tracks[t_idx].update(detections[d_idx])
            used_t.add(t_idx)
            used_d.add(d_idx)
            unmatched_tracks.discard(t_idx)
            unmatched_dets.discard(d_idx)

        for d_idx in unmatched_dets:
            self.tracks.append(_Track(detections[d_idx]))

        self.tracks = [
            t
            for i, t in enumerate(self.tracks)
            if i not in unmatched_tracks or t.misses <= self.max_age
        ]
        return self.tracks
