# MaskScope · Face Mask Detection v2

A local computer vision workspace for photos, recorded video and live cameras. Try the built-in group photo, inspect individual predictions and export a frame or its measurements. Runs on a laptop or as an offline Android app.

[Android build](android/README.md) · [Evaluation](docs/evaluation.md) · [2021 paper](legacy/Published%20Paper.pdf) · [Original submission](https://github.com/vijayassrao/FaceMask_Detection/tree/v1-2021)

![MaskScope analysing the generated campus photo, showing two masked faces and one uncovered face](docs/preview.jpg)

## Run on a laptop

Use 64-bit Python 3.11 or 3.12. Tested on Linux with Python 3.12 and CPU inference. The following commands use Bash.

```bash
git clone https://github.com/vijayassrao/FaceMask_Detection.git
cd FaceMask_Detection
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python app.py
```

On Windows use `py -3.12 -m venv .venv` and activate with `.venv\Scripts\Activate.ps1` in PowerShell. Open **[127.0.0.1:8001](http://127.0.0.1:8001)** in a current browser. Stop the server with Ctrl+C.

The first launch downloads about 355 MiB of weights and configuration from OpenCV and Hugging Face. The loader checks SHA-256 hashes before use and reuses local copies on later launches. To prepare for an offline presentation, run `python detector.py` while connected and test the sample once. The server only listens on the local computer.

## A two-minute demo

1. **Start with the example.** The generated campus photo has three faces. Expect two green Mask labels and one red No mask label. Change the face confidence slider to see which detections remain.
2. **Try your own input.** Drop a JPEG, PNG, WebP or browser-supported video on the preview. For a live demonstration choose Start camera and allow camera access. Video runs muted. Pause or seek to inspect a particular frame.
3. **Compare modes.** Count only skips the mask model. It counts visible detections in the current frame. The same person can appear in many frames. No face recognition or identity tracking is performed.
4. **Inspect the result.** Face confidence controls YuNet proposals. In Mask check, the number next to each label is the classifier score. When neither class reaches 80%, the app displays Review. A high score can still be wrong.
5. **Export.** Save frame captures the displayed PNG including any labels or pixelation. CSV contains frame time in seconds, box edges in analysed-frame pixels, face score, label and both mask scores. An empty frame produces a header-only CSV. Video exports cover the current sampled frame.

Frames stay on the computer or phone. The application keeps no gallery or analytics log. Pixelation only covers detected rectangles. Check for missed faces before sharing any image. This educational prototype cannot verify mask fit, diagnose illness or reliably enforce entry rules.

## What changed

| Component | 2021 submission | v2 rebuild |
| --- | --- | --- |
| Face location | OpenCV Caffe SSD with missing files | YuNet ONNX, up to 32 boxes per frame |
| Mask prediction | Original Keras MobileNetV2 | Pretrained, fine-tuned SigLIP classifier |
| Interface | Python scripts and incomplete Flask UI | Responsive local workspace and offline ARM64 Android app |
| Output | OpenCV preview | Annotated PNG, numeric CSV, count-only and review states |
| Validation | Original report and plots | Reproducible tests and a separate 86-image evaluation |

The new model is a third-party fine-tune. This rebuild integrates and evaluates it. The original team trained the older model. No claim about v2 performance is taken from the 2021 paper.

On [86 development images](docs/evaluation.md), the detector matched 319 of 419 annotated faces and made 48 unmatched predictions. Of 307 matched faces labelled with or without a mask, the desktop classifier got 270 right, got 12 wrong and flagged 25 for review. Small faces in crowded scenes remain a limitation.

## How inference works

The browser captures at most 1440 pixels on the long edge and submits one JPEG at a time. YuNet searches a resized image with up to 2× enlargement and a 960-pixel long-edge cap. The detector maps boxes back to the captured frame. The classifier processes RGB face crops at 224 × 224 in batches of eight on desktop. Android uses the same label order with a quantized ONNX model. Each overlay stays attached to its analysed frame. Slower devices skip intervening video frames.

| File | Purpose |
| --- | --- |
| [detector.py](detector.py) | Download verification, face detection, preprocessing and inference |
| [app.py](app.py) | Local HTTP server and input validation |
| [static](static) | Shared user interface, camera lifecycle, overlays and exports |
| [android](android) | Native model runner, offline WebView, model conversion and build |
| [evaluate.py](evaluate.py) | Match predictions against COCO-format annotations |
| [test_app.py](test_app.py) | Run `python -m unittest -v` against the real models |

## Project history and credits

The original 2021 final-year project at Canara Engineering College was developed by Vijaya S Rao, Kannika V Prabhu, Kishan Kumar Shetty and Monteiro Avelino Anil with Assistant Prof. Geethalaxmi. Their June 2021 JETIR paper, *COVID-19 Precaution Technique By Real Time Face Mask Detector Using Machine Learning*, is preserved with the [report](legacy/Report.pdf), [presentation](legacy/Face_mask%20ppt%20%281%29.pptx), [training plot](legacy/plot.png), scripts, weights and videos in [legacy](legacy/). Those files document the original work and use historical dependencies.

The v2 pipeline uses [OpenCV YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) and [prithivMLmods/Face-Mask-Detection](https://huggingface.co/prithivMLmods/Face-Mask-Detection). See [component notices](android/NOTICES.txt). The example photograph is AI-generated. The upload-and-example workflow took inspiration from [Roboflow Playground](https://playground.roboflow.com/object-detection).
