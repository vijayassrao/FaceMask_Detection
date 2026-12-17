"""Download the pinned development sample for local evaluation only."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

SOURCE = ("https://huggingface.co/ZhafranR/face-mask-detection-verihub/resolve/"
          "bec0a7a67cf1c5b81af76723889fc000ff83a541/dataset/augmented/coco/test/")


def fetch(name):
    with urlopen(SOURCE + name, timeout=90) as response:
        return response.read()


if __name__ == "__main__":
    folder = Path("models/evaluation")
    folder.mkdir(exist_ok=True, parents=True)
    data = fetch("_annotations.coco.json")
    if hashlib.sha256(data).hexdigest() != "a897f9fa839c605381d4604b05d2adaaa80c1f3bb5295460dfb894ab8d7df8aa":
        raise ValueError("Unexpected annotation file")
    (folder / "truth.json").write_bytes(data)
    for image in json.loads(data)["images"]:
        name = image["file_name"]
        if name != Path(name).name or not name.endswith(".png"):
            raise ValueError("Invalid image name")
        path = folder / name
        if not path.exists():
            print(name, flush=True)
            path.write_bytes(fetch(name))
