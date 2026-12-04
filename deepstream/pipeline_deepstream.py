"""
DeepStream pipeline skeleton for NVIDIA GPU hosts.

This module requires DeepStream (`gi.repository.Gst`, `pyds`) and will not
run on Intel-only machines. Local testing uses backend/pipeline instead.
"""

from __future__ import annotations

import sys

try:
    import gi

    gi.require_version("Gst", "1.0")
    from gi.repository import GLib, Gst
except ImportError as exc:  # pragma: no cover - expected on this laptop
    raise SystemExit(
        "NVIDIA DeepStream / GStreamer is not available on this machine. "
        "Use the CPU pipeline in backend/pipeline for local testing."
    ) from exc

try:
    import pyds
except ImportError as exc:  # pragma: no cover
    raise SystemExit("pyds is not installed. Install NVIDIA DeepStream SDK.") from exc


RTSP_URI = "rtsp://127.0.0.1:8554/cctv"


def _osdtxt(frame_meta, obj_meta):
    display = pyds.nvds_acquire_display_meta_from_pool(frame_meta)
    display.num_labels = 1
    py = display.text_params[0]
    py.display_text = f"ID {obj_meta.object_id}"
    py.x_offset = int(obj_meta.rect_params.left)
    py.y_offset = max(0, int(obj_meta.rect_params.top) - 20)
    pyds.nvds_add_display_meta_to_frame(frame_meta, display)


def _probe(pad, info, user_data):
    gst_buffer = info.get_buffer()
    if not gst_buffer:
        return Gst.PadProbeReturn.OK
    batch = pyds.gst_buffer_get_nvds_batch_meta(hash(gst_buffer))
    l_frame = batch.frame_meta_list
    while l_frame is not None:
        frame_meta = pyds.NvDsFrameMeta.cast(l_frame.data)
        l_obj = frame_meta.obj_meta_list
        while l_obj is not None:
            obj_meta = pyds.NvDsObjectMeta.cast(l_obj.data)
            _osdtxt(frame_meta, obj_meta)
            # Line-crossing events should be taken from nvdsanalytics meta
            # and inserted into PostgreSQL crossing_events (same schema as CPU path).
            try:
                l_obj = l_obj.next
            except StopIteration:
                break
        try:
            l_frame = l_frame.next
        except StopIteration:
            break
    return Gst.PadProbeReturn.OK


def main():
    Gst.init(None)
    pipeline = Gst.parse_launch(
        f"nvurisrcbin uri={RTSP_URI} ! mux.sink_0 "
        "nvstreammux name=mux batch-size=1 width=1920 height=1080 live-source=1 ! "
        "nvinfer config-file-path=configs/config_infer_primary_yolo.txt ! "
        "nvtracker ll-config-file=configs/config_tracker.yml "
        "ll-lib-file=/opt/nvidia/deepstream/deepstream/lib/libnvds_nvmultiobjecttracker.so ! "
        "nvinfer config-file-path=configs/config_infer_secondary_color.txt ! "
        "nvdsanalytics config-file=configs/config_nvdsanalytics.txt ! "
        "nvmultistreamtiler rows=1 columns=1 width=1280 height=720 ! "
        "nvdsosd ! nveglglessink"
    )
    sink_pad = pipeline.get_by_name("mux").get_static_pad("src")
    if sink_pad:
        sink_pad.add_probe(Gst.PadProbeType.BUFFER, _probe, None)
    pipeline.set_state(Gst.State.PLAYING)
    loop = GLib.MainLoop()
    try:
        loop.run()
    except KeyboardInterrupt:
        pipeline.set_state(Gst.State.NULL)
        sys.exit(0)


if __name__ == "__main__":
    main()
