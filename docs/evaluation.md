# MaskScope v2 evaluation

## What the numbers measure

The input is the 86-image COCO test folder from [ZhafranR/face-mask-detection-verihub](https://huggingface.co/ZhafranR/face-mask-detection-verihub/tree/bec0a7a67cf1c5b81af76723889fc000ff83a541/dataset/augmented/coco/test). It has 419 annotated boxes, including 314 with a mask, 91 without and 14 with incorrect wear. We used this set to choose a resize factor, so these are development results. Training-set overlap with the pretrained classifier is unknown. A larger independent evaluation would be needed for deployment.

YuNet proposals are matched in descending confidence order to the best remaining annotation in the same image. Each annotation can be used once. A match requires intersection over union of at least 0.50. The app processes at most 32 faces per frame. These measurements use the downloaded images directly, without browser JPEG recompression.

| Resize limit | Minimum face score | Predictions | Matches | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1× | 0.70 | 287 | 235 | 81.9% | 56.1% |
| **2× (default)** | **0.70** | **367** | **319** | **86.9%** | **76.1%** |
| 2× | 0.50 | 439 | 332 | 75.6% | 79.2% |
| 3× | 0.70 | 372 | 321 | 86.3% | 76.6% |

All runs cap the long edge at 960 pixels. The default found 84 more annotated faces than the first configuration. Moving to 3× added just two matches and three extra false positives. The default still missed 100 annotations and produced 48 unmatched predictions. For this reason pixelation requires a manual check.

## Classification

The binary classifier is scored only on matched boxes labelled with or without a mask. Incorrect wear has no dedicated model class and is excluded here. Review means neither score reached 0.80. INT8 results use the APK model in desktop ONNX Runtime on the same boxes with bilinear resizing. Device preprocessing and camera conditions can differ.

| Model | Ground truth | Correct | Wrong | Review |
| --- | --- | ---: | ---: | ---: |
| Desktop | Mask | 196 | 11 | 16 |
| Desktop | No mask | 74 | 1 | 9 |
| INT8 | Mask | 196 | 11 | 16 |
| INT8 | No mask | 74 | 1 | 9 |

Of 319 matched faces, 12 were labelled as incorrect wear. On the remaining 307, each classifier gave 270 correct labels, 12 wrong labels and 25 reviews. This is 87.9% correct across matched binary cases, or 95.7% among the 282 cases where a label was issued. Equal totals do not establish identical predictions on every face.

Including missed detections, 270 of the original 405 binary annotations were both located and correctly labelled (66.7%). This last measure still does not penalize unmatched predictions. Use the localization figures alongside it. See the [raw run counts](results.json).

## Reproduce

Start in the repository root with the desktop dependencies installed. Review the [dataset source](https://huggingface.co/ZhafranR/face-mask-detection-verihub) before downloading the examples. The images stay in the ignored models folder.

```bash
python docs/fetch_eval.py
python evaluate.py models/evaluation
```

For the side-by-side comparison, follow the [Android model export steps](../android/README.md) and then run the command below.

```bash
python evaluate.py models/evaluation --mobile models/mask-int8.onnx
```

## Verification scope

- Four integration tests run the actual classifier and detector through the Flask test client. Cases cover the generated group photo, count-only mode, an empty frame and malformed input.
- Chromium smoke tests exercised the sample, image upload, WebM input, a simulated camera, the overlay controls, and PNG and CSV downloads. Layouts were inspected at desktop and mobile widths.
- Android checks covered Java compilation, model packaging, ARM64 libraries, ZIP alignment and APK signature verification. A physical phone test is still needed for WebView camera access, the file picker, Downloads integration and thermal performance.

For a phone smoke test, open the app in airplane mode, wait for three sample detections, deny camera permission once and check that the sample can be restored. Then allow the camera, switch between modes and try saving a pixelated frame. Inspect the Downloads folder and verify the camera stops after leaving the app.
