"""Exercise address restrictions and stream cleanup without needing a webcam."""
import unittest
from unittest.mock import patch

import cv2
import numpy as np

from app import create_app
from cameras import frames, valid_camera


class CameraTests(unittest.TestCase):
    def test_addresses(self):
        for url in ["http://192.168.1.2:8080/video", "https://10.0.0.4/mjpeg",
                    "rtsp://172.16.0.2:554/ch1"]:
            self.assertTrue(valid_camera(url), url)
        for url in ["http://127.0.0.1", "http://169.254.169.254/", "file:///etc/passwd",
                    "rtsp://user:password@192.168.1.2", "http://example.com",
                    "rtsp://10.0.0.1:99999", "http://172.32.1.1", None]:
            self.assertFalse(valid_camera(url), url)

    def test_endpoint_requires_local_app_header(self):
        client = create_app(None).test_client()
        self.assertEqual(client.post("/camera", json={}).status_code, 403)
        self.assertEqual(client.post("/camera", headers={"X-MaskScope": "camera"},
                                    json={"url": "file:///tmp/video"}).status_code, 400)

    @patch("cameras.cv2.VideoCapture")
    def test_disconnect_releases_decoder(self, capture):
        device = capture.return_value
        device.read.return_value = (True, np.zeros((40, 60, 3), np.uint8))
        feed = frames("rtsp://10.0.0.2:554/test")
        packet = next(feed)
        self.assertEqual(int.from_bytes(packet[:4], "big"), len(packet) - 4)
        decoded = cv2.imdecode(np.frombuffer(packet[4:], np.uint8), cv2.IMREAD_COLOR)
        self.assertEqual(decoded.shape, (40, 60, 3))
        feed.close()
        device.release.assert_called_once()
