"""Evaluate localization and mask decisions separately on COCO-style annotations."""
import argparse
from collections import Counter
import json
from pathlib import Path

import cv2
import numpy as np

from detector import Detector


def iou(box, annotation):
    x, y, r, b = box
    a, c, w, h = annotation["bbox"]
    overlap = max(0, min(r, a + w) - max(x, a)) * max(0, min(b, c + h) - max(y, c))
    return overlap / ((r - x) * (b - y) + w * h - overlap)


def mobile_model(path):
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def mobile_score(session, frame, face):
    x, y, r, b = face["box"]
    rgb = cv2.resize(frame[y:b, x:r], (224, 224))[:, :, ::-1]
    pixels = rgb.transpose(2, 0, 1)[None].astype(np.float32) / 127.5 - 1
    logits = session.run(None, {"pixels": pixels})[0][0]
    return float(1 / (1 + np.exp(logits[1] - logits[0])))


def evaluate(folder, mobile):
    data = json.loads((folder / "truth.json").read_text())
    categories = {c["id"]: c["name"] for c in data["categories"]}
    detector = Detector()
    counts = Counter()
    for img in data["images"]:
        path = folder / img["file_name"]
        frame = cv2.imread(str(path))
        if frame is None:
            raise ValueError(f"Missing image {path}")
        truth = [a for a in data["annotations"] if a["image_id"] == img["id"]]
        counts["images"] += 1
        counts["annotations"] += len(truth)
        for face in sorted(detector.detect(frame), key=lambda x: -x["confidence"]):
            counts["predictions"] += 1
            match = max(truth, key=lambda a: iou(face["box"], a), default=None)
            if not match or iou(face["box"], match) < 0.5:
                continue
            truth.remove(match)
            counts["matched"] += 1
            label = categories[match["category_id"]]
            if label not in ("with_mask", "without_mask"):
                counts["other"] += 1
                continue
            scores = {"desktop": face["mask"]}
            if mobile:
                scores["int8"] = mobile_score(mobile, frame, face)
            for model, score in scores.items():
                result = "correct" if (score >= 0.5) == (label == "with_mask") else "wrong"
                if 0.2 < score < 0.8:
                    result = "review"
                counts[f"{model} {label} {result}"] += 1
    print(json.dumps(counts, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--mobile", type=Path)
    args = parser.parse_args()
    evaluate(args.folder, mobile_model(args.mobile) if args.mobile else None)
