"""Run against real weights with python -m unittest -v."""
import unittest
import cv2
import numpy as np

from app import create_app
from detector import Detector, ROOT


class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = create_app(Detector()).test_client()
        cls.sample = (ROOT / "static/campus.jpg").read_bytes()

    def post(self, payload, query=""):
        return self.client.post("/analyze" + query, data=payload, content_type="image/jpeg")

    def test_campus(self):
        faces = self.post(self.sample).get_json()["faces"]
        self.assertEqual([f["mask"] >= 0.8 for f in faces], [True, False, True])
        self.assertGreater(faces[1]["bare"], 0.8)
        for face in faces:
            self.assertAlmostEqual(face["mask"] + face["bare"], 1, places=5)

    def test_count_only(self):
        faces = self.post(self.sample, "?mode=count").get_json()["faces"]
        self.assertEqual(len(faces), 3)
        self.assertTrue(all("mask" not in f for f in faces))

    def test_empty_frame(self):
        _, jpeg = cv2.imencode(".jpg", np.zeros((320, 480, 3), dtype=np.uint8))
        self.assertEqual(self.post(jpeg.tobytes()).get_json()["faces"], [])

    def test_reject_invalid_input(self):
        self.assertEqual(self.post(b"bad data").status_code, 400)
        self.assertEqual(self.post(self.sample, "?threshold=1.2").status_code, 400)
        self.assertEqual(self.client.post("/analyze", data=b"text").status_code, 415)


if __name__ == "__main__":
    unittest.main()
