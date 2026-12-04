import threading

import cv2

from db import insert_crossing
from pipeline.color_classifier import classify_vehicle_color
from pipeline.detector import VehicleDetector
from pipeline.line_crossing import LineCrossingCounter
from pipeline.tracker import SortTracker


class VideoEngine:
    def __init__(self):
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self._detector = None
        self.tracker = SortTracker()
        self.counter = LineCrossingCounter()
        self.original_jpeg = None
        self.processed_jpeg = None
        self.status = {
            "state": "idle",
            "mode": None,
            "source": "",
            "message": "Idle",
            "frames_processed": 0,
        }

    def _set_status(self, **kwargs):
        with self._lock:
            self.status.update(kwargs)

    def get_status(self):
        with self._lock:
            return dict(self.status)

    def get_jpeg(self, which):
        with self._lock:
            data = self.original_jpeg if which == "original" else self.processed_jpeg
            return data

    def _store_frames(self, original, processed):
        ok1, enc1 = cv2.imencode(".jpg", original, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        ok2, enc2 = cv2.imencode(".jpg", processed, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        with self._lock:
            if ok1:
                self.original_jpeg = enc1.tobytes()
            if ok2:
                self.processed_jpeg = enc2.tobytes()

    def is_running(self):
        return self._thread is not None and self._thread.is_alive()

    def stop(self):
        self._stop.set()
        if self._thread and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=8)
        self._thread = None
        if self.status.get("state") == "running":
            self._set_status(state="stopped", message="Stopped")

    def start(self, source, source_type, loop=False):
        if self.is_running():
            self.stop()
        self._stop.clear()
        self.tracker.reset()
        self._set_status(
            state="running",
            mode=source_type,
            source=str(source),
            message="Starting capture",
            frames_processed=0,
        )
        self._thread = threading.Thread(
            target=self._run,
            args=(source, source_type, loop),
            daemon=True,
        )
        self._thread.start()

    def _open_capture(self, source):
        source_str = str(source)
        if source_str.startswith("rtsp://"):
            cap = cv2.VideoCapture(source_str, cv2.CAP_FFMPEG)
        else:
            cap = cv2.VideoCapture(source_str)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def _ensure_detector(self):
        if self._detector is None:
            self._set_status(message="Loading YOLO model on CPU")
            self._detector = VehicleDetector()

    def _annotate(self, frame, tracks, line_y):
        vis = frame.copy()
        height, width = vis.shape[:2]
        cv2.line(vis, (0, line_y), (width, line_y), (0, 220, 255), 2)
        cv2.putText(vis, "COUNT LINE", (10, max(20, line_y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 220, 255), 2)
        for track in tracks:
            x1, y1, x2, y2 = track.bbox
            color = (40, 200, 40)
            cv2.rectangle(vis, (x1, y1), (x2, y2), color, 2)
            label = f"ID {track.id} {track.vehicle_type} {track.color or ''}"
            cv2.putText(vis, label.strip(), (x1, max(20, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            cx, cy = track.centroid
            cv2.circle(vis, (cx, cy), 3, (0, 0, 255), -1)
        return vis

    def _run(self, source, source_type, loop):
        cap = None
        try:
            self._ensure_detector()
            cap = self._open_capture(source)
            if not cap.isOpened():
                self._set_status(state="error", message=f"Cannot open source: {source}")
                return

            self._set_status(message="Processing frames")
            frames = 0
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok or frame is None:
                    if loop:
                        cap.release()
                        cap = self._open_capture(source)
                        continue
                    self._set_status(state="completed", message="Video finished")
                    break

                detections = self._detector.detect(frame)
                tracks = self.tracker.update(detections)
                height = frame.shape[0]
                line_y = self.counter.line_y(height)

                for track in tracks:
                    if track.color is None and track.hits >= 1:
                        track.color = classify_vehicle_color(frame, track.bbox)
                    direction = self.counter.update(track, height)
                    if direction:
                        try:
                            insert_crossing(
                                vehicle_id=track.id,
                                vehicle_type=track.vehicle_type,
                                color=track.color or "unknown",
                                direction=direction,
                                source_type=source_type,
                            )
                        except Exception as exc:
                            self._set_status(message=f"DB insert failed: {exc}")

                processed = self._annotate(frame, tracks, line_y)
                self._store_frames(frame, processed)
                frames += 1
                if frames % 5 == 0:
                    self._set_status(frames_processed=frames, message="Processing frames")

            if self.status.get("state") == "running":
                self._set_status(state="completed", frames_processed=frames, message="Processing stopped")
        except Exception as exc:
            self._set_status(state="error", message=str(exc))
        finally:
            if cap is not None:
                cap.release()
