import requests

from config import MEDIAMTX_API, MEDIAMTX_PATH


def set_live_source(rtsp_url):
    url = f"{MEDIAMTX_API}/v3/config/paths/patch/{MEDIAMTX_PATH}"
    response = requests.patch(url, json={"source": rtsp_url}, timeout=8)
    if response.status_code == 404:
        add_url = f"{MEDIAMTX_API}/v3/config/paths/add/{MEDIAMTX_PATH}"
        response = requests.post(add_url, json={"source": rtsp_url}, timeout=8)
    response.raise_for_status()


def reset_to_publisher():
    url = f"{MEDIAMTX_API}/v3/config/paths/patch/{MEDIAMTX_PATH}"
    response = requests.patch(url, json={"source": "publisher"}, timeout=8)
    if response.status_code != 404:
        response.raise_for_status()


def mediamtx_health():
    response = requests.get(f"{MEDIAMTX_API}/v3/config/global/get", timeout=3)
    response.raise_for_status()
    return True
