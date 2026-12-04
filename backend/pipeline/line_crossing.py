from config import LINE_Y_RATIO


class LineCrossingCounter:
    """Count a track once per actual line crossing, with IN/OUT from motion."""

    def __init__(self, line_y_ratio=LINE_Y_RATIO):
        self.line_y_ratio = line_y_ratio

    def line_y(self, frame_height):
        return int(frame_height * self.line_y_ratio)

    def update(self, track, frame_height):
        line_y = self.line_y(frame_height)
        _, cy = track.centroid
        current_side = "above" if cy < line_y else "below"
        previous_side = track.side
        track.side = current_side
        if previous_side is None or previous_side == current_side:
            return None
        if previous_side == "above" and current_side == "below":
            return "IN"
        if previous_side == "below" and current_side == "above":
            return "OUT"
        return None
