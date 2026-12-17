# MaskScope Live for Android · 2.1.0

This is an ARM64 test build for Android 10 or later with a current Android System WebView. It uses the same HTML and JavaScript as the desktop app. A Java bridge sends frames to OpenCV and ONNX Runtime on the phone. Network permission supports direct HTTP(S) MJPEG feeds on your local network. The camera and file modes run offline. The Project link opens the system browser.

## Try the APK

1. Open the signed APK on your phone. If prompted, allow the file manager to install this app, then turn off that permission again after installing.
2. Start MaskScope Live. Tap **How to use** for the built-in guide. The campus example should show two masks and one uncovered face. The first analysis includes model startup.
3. Tap **Upload image** or **Upload video** to select a local photo or a short video. **Start camera** requests camera permission. Choose a front, rear or available external camera from the menu.
4. Switch to **Count only** for faster detection. Tap **Pixelate faces**, review the result and save a PNG or CSV in Downloads.

The model runs on the CPU. Large groups can be slow. The video view samples frames, so it can miss brief appearances. Allow space for the APK, extracted libraries and about 89 MB of cached models. Rebuilt test APKs signed with a different key require uninstalling the old app first.

## Rebuild from the repository root

Use Linux, JDK 17, Android SDK Platform 35, Build Tools 35.0.0, curl, zip and unzip. Activate the desktop Python environment first. Set ANDROID_HOME to the SDK root.

```bash
python -m pip install onnx==1.23.2 onnxruntime==1.32.0
python android/export.py
bash android/build.sh
```

The export converts the pinned classifier to ONNX opset 17, then quantizes matrix weights to 8 bits. The build downloads checksum-verified ARM64 dependencies, packages both models and the local UI, generates a local test key under ~/.android on first use, signs MaskScope-Live-v2.1.apk and verifies the signature. Keep that key private. Use a separately managed release key for distribution. This build is for testing.

The GitHub release and local APK may use different test signing keys. See the [user guide](../docs/guide.md) and [component notices](NOTICES.txt).
