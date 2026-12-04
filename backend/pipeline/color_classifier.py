import cv2
import numpy as np


def classify_vehicle_color(frame, bbox):
    """Secondary color classifier on a cropped vehicle box (HSV, CPU)."""
    x1, y1, x2, y2 = bbox
    h, w = frame.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    if x2 - x1 < 8 or y2 - y1 < 8:
        return "unknown"

    crop = frame[y1:y2, x1:x2]
    ch, cw = crop.shape[:2]
    inner = crop[int(ch * 0.2) : int(ch * 0.8), int(cw * 0.2) : int(cw * 0.8)]
    if inner.size == 0:
        inner = crop

    hsv = cv2.cvtColor(inner, cv2.COLOR_BGR2HSV)
    pixels = hsv.reshape(-1, 3)
    if len(pixels) == 0:
        return "unknown"

    h_vals = pixels[:, 0].astype(int)
    s_vals = pixels[:, 1].astype(int)
    v_vals = pixels[:, 2].astype(int)

    low_sat = s_vals < 40
    if np.mean(low_sat) > 0.55:
        mean_v = float(np.mean(v_vals[low_sat])) if np.any(low_sat) else float(np.mean(v_vals))
        if mean_v < 50:
            return "black"
        if mean_v > 170:
            return "white"
        return "gray"

    chromatic = ~low_sat
    if not np.any(chromatic):
        return "gray"
    hue = int(np.median(h_vals[chromatic]))
    sat = int(np.median(s_vals[chromatic]))
    val = int(np.median(v_vals[chromatic]))

    if val < 45:
        return "black"
    if sat < 35 and val > 170:
        return "white"
    if sat < 35:
        return "gray"
    if hue <= 10 or hue >= 170:
        return "red"
    if 11 <= hue <= 20:
        return "orange"
    if 21 <= hue <= 32:
        return "yellow"
    if 33 <= hue <= 85:
        return "green"
    if 86 <= hue <= 130:
        return "blue"
    if 131 <= hue <= 169:
        return "purple"
    return "unknown"
