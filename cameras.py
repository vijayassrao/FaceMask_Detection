"""Read a user-selected LAN camera without persisting its address or frames."""
from ipaddress import IPv4Address, IPv4Network
from urllib.parse import urlsplit

import cv2
from flask import Response, request

LAN = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


def valid_camera(url):
    if not isinstance(url, str) or len(url) > 2048 or any(c.isspace() for c in url):
        return False
    try:
        target = urlsplit(url)
        address = IPv4Address(target.hostname)
        return (target.scheme in ("rtsp", "http", "https")
                and any(address in network for network in LAN)
                and target.username is None and not target.fragment and target.port != 0
                and "\\" not in url and "|" not in url
                and not any(ord(c) < 32 for c in url))
    except (ValueError, TypeError):
        return False


def frames(url):
    # Keep the decoder in the response generator so disconnects release it.
    capture = cv2.VideoCapture()
    try:
        if not capture.open(url, cv2.CAP_FFMPEG, [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 6000,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC, 6000,
        ]):
            return
        while True:
            ok, image = capture.read()
            if not ok:
                break
            h, w = image.shape[:2]
            if max(h, w) > 1440:
                scale = 1440 / max(h, w)
                image = cv2.resize(image, (max(1, round(w * scale)), max(1, round(h * scale))))
            ok, jpg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 90])
            if ok:
                yield len(jpg).to_bytes(4, "big") + jpg.tobytes()
    finally:
        capture.release()


def camera_response():
    # A custom header forces cross-origin fetches to preflight. No CORS is enabled.
    if request.headers.get("X-MaskScope") != "camera" or not request.is_json:
        return {"error": "Use the local camera dialog."}, 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not valid_camera(data.get("url")):
        return {"error": "Use the camera's private IPv4 stream address."}, 400
    return Response(frames(data["url"]), mimetype="application/octet-stream",
                    headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
