# MaskScope for Android · 2.0.0

This is an ARM64 test build for Android 10 or later with a current Android System WebView. It uses the same HTML and JavaScript as the desktop app. A Java bridge sends frames to OpenCV and ONNX Runtime on the phone. There is no internet permission. The Project link opens the system browser.

## Try the APK

1. Open the signed APK on your phone. If prompted, allow the file manager to install this app, then turn off that permission again after installing.
2. Start MaskScope. The campus example should show two masks and one uncovered face. The first analysis includes model startup.
3. Tap **Open file** to select a local photo or a short video. **Start camera** requests camera permission. The phone uses the front camera by default.
4. Switch to **Count only** for faster detection. Tap **Pixelate faces**, review the result and save a PNG or CSV in Downloads.

The model runs on the CPU. Large groups can be slow. The video view samples frames, so it can miss brief appearances. Allow space for the APK, extracted libraries and about 89 MB of cached models. Rebuilt test APKs signed with a different key require uninstalling the old app first.

## Rebuild from the repository root

Use Linux, JDK 17, Android SDK Platform 35, Build Tools 35.0.0, curl, zip and unzip. Activate the desktop Python environment first. Set ANDROID_HOME to the SDK root.

```bash
python -m pip install onnx==1.23.2 onnxruntime==1.32.0
python android/export.py
bash android/build.sh
```

The export converts the pinned classifier to ONNX opset 17, then quantizes matrix weights to 8 bits. The build downloads checksum-verified ARM64 dependencies, packages both models and the local UI, generates a local test key under ~/.android on first use, signs MaskScope-v2.apk and verifies the signature. Keep that key private. Use a separately managed release key for distribution. This build is for testing.

The distributed test build has SHA-256
`5cbd724dba486b82934fb552e11c16d5b125d7acef45408e4a474c5d288b5872`.
Fresh builds have different signatures and timestamps. See [component credits](NOTICES.txt).
