# NVIDIA DeepStream (deployment on GPU hardware only)

This folder is **not** used on the intern laptop. That machine has Intel UHD Graphics and no NVIDIA GPU, so local inference runs as a CPU YOLO + SORT pipeline in `backend/pipeline/`.

Do not describe the CPU pipeline as DeepStream.

Use these configs on a host that has:

- NVIDIA GPU
- NVIDIA DeepStream SDK
- TensorRT engines for the primary detector and secondary color classifier

Pipeline intended here:

1. MediaMTX RTSP `rtsp://127.0.0.1:8554/cctv`
2. `nvstreammux`
3. Primary `nvinfer` (YOLO / TrafficCamNet)
4. `nvtracker` (NvDCF)
5. Secondary `nvinfer` on vehicle crops (color)
6. `nvdsanalytics` line crossing
7. Probe inserts into PostgreSQL `crossing_events`

Start (on a DeepStream host):

```bash
deepstream-app -c configs/deepstream_app_config.txt
```

Or:

```bash
python3 pipeline_deepstream.py
```
