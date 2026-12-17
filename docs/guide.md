# MaskScope Live user guide

[Open the browser demo](https://vijayassrao.github.io/maskscope/) · [Download builds](https://github.com/vijayassrao/FaceMask_Detection/releases/latest) · [Project overview](../README.md)

## Navigate the workspace

Select **How to use** in the top bar on any platform. Expand a topic, then select its **Find** button to close the guide and highlight that control. Close takes you back without changing the current source. The information icon opens the project history.

<img src="guide.jpg" alt="How to use panel on a phone with controls for navigation, uploads and cameras" width="300">

1. **Source controls** at the top choose an image, recording or live camera. Choosing another source replaces the current frame. Save anything you want to keep first.
2. **Preview** shows the analysed frame with boxes. Select Load sample at any time to return to the built-in group photo.
3. **Frame results** and **Analysis settings** appear on the right on wide screens. Scroll down on a phone.
4. **Save frame** and **Export CSV** sit below the preview.

## First check

Open the app, leave Mask check selected and wait for the campus sample. At 70% face confidence the expected result is three faces, two wearing masks and one uncovered. The browser downloads about 100 MB of runtime and model files on first use. Android includes its models. The desktop edition downloads weights at startup and reuses them.

## Use your own media

- **Upload image** opens the photo picker. Choose a JPEG or PNG. Detection begins once the photo is decoded.
- **Upload video** opens the video picker. Choose an MP4 or WebM your browser can play. Pause, drag the position slider, then Resume. Playback is muted. Stop returns to the sample. If a dashcam recording uses an unsupported codec, convert a copy to H.264 MP4.
- On desktop, drop a file onto the preview as an alternative.

## Use a camera

Choose Default camera and select **Start camera**. Grant permission. Reopen the camera menu to see device names. Choose Front camera, Rear camera or a named device. Changing the selection while a camera is active switches the stream. **Pause** keeps the device open. **Stop camera** releases it.

For a laptop webcam, connect a USB camera or an HDMI capture adapter before opening the list. For a phone, the browser or Android System WebView must expose the camera. Some Android devices do not expose external USB cameras. If the camera is busy, close the other video app and retry. Check camera permissions in your browser’s site settings or under Android Settings → Apps → MaskScope Live → Permissions.

## Use an IP camera or dashcam

| Source | Browser demo | Desktop | Android |
| --- | --- | --- | --- |
| Camera visible in the device list | Yes | Yes | Yes |
| HTTP(S) MJPEG stream | Use desktop | Yes | Yes |
| RTSP stream | Use desktop | Yes, compatible codecs | Use desktop |
| Proprietary camera app | Export a clip | Export a clip | Export a clip |

1. Connect to the camera’s Wi-Fi or put the camera and device on the same trusted network. Enable its supported stream if necessary.
2. Find the **direct video URL** in the camera manual. A login page or pairing QR code will not work. Example addresses are `http://192.168.1.20:8080/video` for MJPEG and `rtsp://192.168.1.20:554/stream1` for RTSP. The path and port depend on your model.
3. On desktop or Android select **IP camera**, enter the full address and select **Connect**. The input accepts private IPv4 addresses in the 10.x, 172.16–31.x or 192.168.x ranges. Embedded usernames and passwords are rejected. Leave the camera’s security enabled. If authentication is required, use an authorised webcam adapter or export a recording.
4. Check that the preview updates. Select **Stop** to disconnect. If the stream fails, confirm Wi-Fi, protocol, port, camera settings and URL. Unencrypted HTTP or RTSP traffic can be visible to others on the network.

## Read and export a result

- Green means Mask, red means No mask and amber means Review. Review appears when neither mask score reaches 80%. These are model predictions, not an assessment of fit.
- **Face confidence** changes which faces are considered. Lower it to find more candidates, raise it to suppress false boxes. **Count only** skips mask classification and shows blue face detection scores. Counts cover the current frame, up to 32 faces.
- **Pixelate faces** hides detected regions. A missed face stays visible. Review before sharing. Toggle boxes and labels independently.
- **Save frame** downloads the current PNG. **Export CSV** saves one row per detection including box edges, time and scores. Files go to browser downloads or Android Downloads. These controls export the displayed frame only. Performance varies by device and video frames may be skipped.
