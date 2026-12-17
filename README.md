# MaskScope Live · Face Mask Detection 2.1

MaskScope started as our 2021 final-year computer vision project at Canara Engineering College. The updated tool finds faces in a photo, video or live camera feed, predicts mask presence, and lets you review uncertain cases. You can also count detections, pixelate faces and export an annotated image or numeric results. It runs inference on the device you use.

## Choose how to run it

| Edition | Get started | Best for |
| --- | --- | --- |
| **Browser** | [Open the live demo](https://vijayassrao.github.io/maskscope/) · [Download website ZIP](https://github.com/vijayassrao/FaceMask_Detection/releases/latest/download/MaskScope-Browser.zip) | Try the project without installing Python |
| **Desktop** | [Download desktop ZIP](https://github.com/vijayassrao/FaceMask_Detection/releases/latest/download/MaskScope-Desktop.zip) | Run a local Python tool with webcam, MJPEG and RTSP support |
| **Android** | [Download the APK](https://github.com/vijayassrao/FaceMask_Detection/releases/latest/download/MaskScope-Live-v2.1.apk) | ARM64 phones running Android 10 or newer, with on-device models |

[User guide](docs/guide.md) · [All releases](https://github.com/vijayassrao/FaceMask_Detection/releases) · [Evaluation](docs/evaluation.md) · [2021 paper](legacy/Published%20Paper.pdf) · [Original submission](https://github.com/vijayassrao/FaceMask_Detection/tree/v1-2021)

![MaskScope Live analysing a generated group photo with the updated source controls](docs/preview.jpg)

## 1. Use or deploy the browser edition

Open the [GitHub Pages demo](https://vijayassrao.github.io/maskscope/) in a current Chrome or Edge tab. Wait for the group example, then choose **Upload image**, **Upload video** or **Start camera**. Press **How to use** for an interactive guide. Allow camera permission only when you want a live view.

An ONNX Runtime Web worker loads YuNet and an INT8 mask classifier. The first mask check fetches about 100 MB from GitHub and jsDelivr. Images stay inside the browser. Use the desktop tool for network streams. Browser inference uses a 640-pixel detector input and can differ from desktop results.

To host your own copy, extract the website ZIP and publish the contents of its **site** directory on an HTTPS static host. For a local preview, open a terminal inside **site**, run `python -m http.server 8080 --bind 127.0.0.1` and visit [localhost](http://127.0.0.1:8080). Directly opening the HTML file will not load the worker. From a source checkout, `python web/build.py` regenerates the same directory. The [web-models branch](https://github.com/vijayassrao/FaceMask_Detection/tree/web-models) contains the model files and notices.

## 2. Run the desktop tool

Download and extract the desktop ZIP, then open a terminal in the folder containing **app.py**. This edition is a Python application with a local browser interface. It includes source code and needs Python installed. If you prefer the full repository, clone it first.


Use 64-bit Python 3.11 or 3.12. Tested on Linux with Python 3.12 and CPU inference. The following commands use Bash.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python app.py
```

On Windows use `py -3.12 -m venv .venv` and activate with `.venv\Scripts\Activate.ps1` in PowerShell. Open **[127.0.0.1:8001](http://127.0.0.1:8001)** in a current browser. Stop the server with Ctrl+C.

The first launch downloads about 355 MiB of weights and configuration from OpenCV and Hugging Face. The loader checks SHA-256 hashes before use and reuses local copies on later launches. To prepare for an offline presentation, run `python detector.py` while connected and test the sample once. The server only listens on the local computer.

Choose **IP camera** for a compatible direct RTSP or HTTP(S) MJPEG feed on your network. Use the [camera guide](docs/guide.md#use-an-ip-camera-or-dashcam) for connection steps and limits.

## 3. Install the Android app

Download **MaskScope-Live-v2.1.apk** from the release links above. Open it on an ARM64 Android 10+ phone and approve installation from your file manager if needed. Launch **MaskScope Live**, select **How to use**, and try the sample. Choose the front or rear camera and allow camera access. For a compatible Wi-Fi camera select **IP camera** and use its MJPEG feed.

The APK contains both models. Local photos, recordings and the phone camera work offline. An IP camera requires network access. The signed test builds use per-build keys. If Android reports a signature conflict when switching builds, uninstall the previous MaskScope Live test build first. The original MaskScope 2.0 app can remain installed. See [Android build instructions](android/README.md).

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
