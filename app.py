"""Loopback-only application. Frames are processed in memory."""
from io import BytesIO
from time import perf_counter
import warnings

import cv2
from flask import Flask, request
import numpy as np
from PIL import Image, ImageOps
from waitress import serve

from detector import Detector
from cameras import camera_response


def create_app(detector):
    app = Flask(__name__)
    app.add_url_rule("/camera", view_func=camera_response, methods=["POST"])
    app.config.update(MAX_CONTENT_LENGTH=5_000_000, TRUSTED_HOSTS=["127.0.0.1", "localhost"])

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    @app.post("/analyze")
    def analyze():
        if request.mimetype != "image/jpeg":
            return {"error": "Expected a JPEG frame."}, 415
        threshold = request.args.get("threshold", 0.7, type=float)
        if not 0.2 <= threshold <= 0.99:
            return {"error": "Invalid detection threshold."}, 400
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(request.get_data()), formats=["JPEG"]) as image:
                    if max(image.size) > 4096 or image.width * image.height > 8_000_000:
                        return {"error": "Frame too large."}, 413
                    rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
        except (OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
            return {"error": "Unreadable JPEG."}, 400
        frame = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        start = perf_counter()
        faces = detector.detect(frame, threshold, request.args.get("mode") != "count")
        return {"faces": faces, "ms": round((perf_counter() - start) * 1000)}

    return app


if __name__ == "__main__":
    app = create_app(Detector())
    print("Open http://127.0.0.1:8001", flush=True)
    serve(app, host="127.0.0.1", port=8001, max_request_body_size=5_000_000)
