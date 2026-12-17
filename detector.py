"""MaskScope v2. YuNet proposals followed by batched SigLIP classification."""
import hashlib
import os
from pathlib import Path
import shutil
from threading import Lock
import urllib.request

import cv2
import numpy as np
from PIL import Image
import torch

ROOT = Path(__file__).resolve().parent
HF = ("https://huggingface.co/prithivMLmods/Face-Mask-Detection/resolve/"
      "d2c18c9b76834c39573c81d3480b1a710e785624/")
ASSETS = {
    "yunet.onnx": (
        "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/"
        "models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    ),
    "siglip/config.json": (HF + "config.json",
        "ce5132a4e880101af063f4b883d9ae756f9d0cd3f5d18ede8a6048832e11395d"),
    "siglip/model.safetensors": (HF + "model.safetensors",
        "1aef3979ebaef6a3b90709e4e39114cb3e8ff0d9029fdc4e3f422167c7161062"),
    "siglip/preprocessor_config.json": (HF + "preprocessor_config.json",
        "9b36b57ebaf20f09bf4c22100ccc21877ea6bfe5aead0c00c59f8af8ccefacfc"),
}


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare():
    directory = ROOT / "models"
    for name, (url, expected) in ASSETS.items():
        path = directory / name
        if path.exists() and checksum(path) == expected:
            continue
        path.parent.mkdir(exist_ok=True, parents=True)
        print(f"Downloading {name} from {url}", flush=True)
        temp = path.with_suffix(".part")
        try:
            with urllib.request.urlopen(url, timeout=120) as response, temp.open("wb") as out:
                shutil.copyfileobj(response, out)
            if checksum(temp) != expected:
                raise ValueError(f"Checksum mismatch for {name}. Check your download.")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    return directory


class Detector:
    def __init__(self):
        os.environ.setdefault("USE_TF", "0")
        from transformers import SiglipForImageClassification, SiglipImageProcessor

        directory = prepare()
        self.net = cv2.FaceDetectorYN.create(str(directory / "yunet.onnx"), "", (320, 320))
        self.lock = Lock()
        torch.set_num_threads(min(4, torch.get_num_threads()))
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.processor = SiglipImageProcessor.from_pretrained(
            directory / "siglip", local_files_only=True
        )
        self.model = SiglipForImageClassification.from_pretrained(
            directory / "siglip", local_files_only=True, use_safetensors=True
        ).eval().to(self.device)

    @torch.inference_mode()
    def detect(self, frame, threshold=0.7, classify=True):
        h, w = frame.shape[:2]
        scale = min(1, 960 / max(w, h))
        size = (max(1, round(w * scale)), max(1, round(h * scale)))
        small = cv2.resize(frame, size)
        with self.lock:
            self.net.setInputSize(size)
            self.net.setScoreThreshold(threshold)
            _, rows = self.net.detect(small)
        if rows is None:
            return []
        faces, crops = [], []
        for row in sorted(rows, key=lambda r: -r[-1])[:32]:
            x, y, width, height = row[:4] / scale
            left, top = max(0, int(x)), max(0, int(y))
            right, bottom = min(w, int(x + width)), min(h, int(y + height))
            if right <= left or bottom <= top:
                continue
            faces.append(dict(box=[left, top, right, bottom], confidence=float(row[-1])))
            if classify:
                crop = frame[top:bottom, left:right]
                crops.append(Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)))
        for offset in range(0, len(crops), 8):
            inputs = self.processor(images=crops[offset:offset+8], return_tensors="pt")
            with self.lock:
                scores = self.model(**inputs.to(self.device)).logits.softmax(-1).tolist()
            for face, (mask, bare) in zip(faces[offset:], scores):
                face.update(mask=mask, bare=bare)
        return sorted(faces, key=lambda face: face["box"][0])


if __name__ == "__main__":
    prepare()
