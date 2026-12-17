package com.vijayassrao.maskscope;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Base64;
import ai.onnxruntime.*;
import java.io.*;
import java.nio.FloatBuffer;
import java.util.*;
import org.json.*;
import org.opencv.android.Utils;
import org.opencv.core.Mat;
import org.opencv.core.Size;
import org.opencv.imgproc.Imgproc;
import org.opencv.objdetect.FaceDetectorYN;

/** Single-worker mobile counterpart to detector.py. */
final class Engine {
    private final OrtEnvironment env = OrtEnvironment.getEnvironment();
    private final OrtSession session;
    private final FaceDetectorYN net;

    private static String copy(Context context, String name) throws IOException {
        File file = new File(context.getCacheDir(), name);
        try (InputStream in = context.getAssets().open(name);
             OutputStream out = new FileOutputStream(file)) {
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        }
        return file.getPath();
    }

    Engine(Context context) throws Exception {
        System.loadLibrary("opencv_java4");
        net = FaceDetectorYN.create(copy(context, "yunet.onnx"), "", new Size(320, 320));
        try (OrtSession.SessionOptions options = new OrtSession.SessionOptions()) {
            options.setIntraOpNumThreads(3);
            session = env.createSession(copy(context, "mask-int8.onnx"), options);
        }
    }

    private double classify(Bitmap frame, int x, int y, int w, int h) throws Exception {
        Bitmap crop = Bitmap.createBitmap(frame, x, y, w, h);
        Bitmap scaled = Bitmap.createScaledBitmap(crop, 224, 224, true);
        int area = 224 * 224;
        int[] colors = new int[area];
        scaled.getPixels(colors, 0, 224, 0, 0, 224, 224);
        if (scaled != crop) scaled.recycle();
        if (crop != frame) crop.recycle();
        float[] pixels = new float[3 * area];
        for (int i = 0; i < area; i++) {
            for (int channel = 0; channel < 3; channel++) {
                int value = (colors[i] >> (16 - 8 * channel)) & 255;
                pixels[channel * area + i] = value / 127.5f - 1f;
            }
        }
        try (OnnxTensor tensor = OnnxTensor.createTensor(env, FloatBuffer.wrap(pixels),
                                                        new long[]{1, 3, 224, 224});
             OrtSession.Result out = session.run(Collections.singletonMap("pixels", tensor))) {
            float[] logits = ((float[][]) out.get(0).getValue())[0];
            return 1.0 / (1 + Math.exp(logits[1] - logits[0]));
        }
    }

    JSONObject analyze(String jpeg, double threshold, boolean classify) throws Exception {
        byte[] bytes = Base64.decode(jpeg, Base64.DEFAULT);
        Bitmap frame = BitmapFactory.decodeByteArray(bytes, 0, bytes.length);
        int w = frame.getWidth(), h = frame.getHeight();
        long start = System.nanoTime();
        double ratio = Math.min(2, 960.0 / Math.max(w, h));
        Size size = new Size(Math.max(1, Math.round(w * ratio)), Math.max(1, Math.round(h * ratio)));
        Mat rgba = new Mat(), bgr = new Mat(), rows = new Mat();
        try {
            Utils.bitmapToMat(frame, rgba);
            Imgproc.cvtColor(rgba, bgr, Imgproc.COLOR_RGBA2BGR);
            Imgproc.resize(bgr, bgr, size);
            net.setInputSize(size);
            net.setScoreThreshold((float) threshold);
            net.detect(bgr, rows);
            List<float[]> boxes = new ArrayList<>();
            for (int i = 0; i < Math.min(32, rows.rows()); i++) {
                float[] row = new float[15];
                rows.get(i, 0, row);
                boxes.add(row);
            }
            boxes.sort((a, b) -> Float.compare(a[0], b[0]));
            JSONArray faces = new JSONArray();
            for (float[] row : boxes) {
                int x = Math.max(0, (int)(row[0] / ratio));
                int y = Math.max(0, (int)(row[1] / ratio));
                int right = Math.min(w, (int)((row[0] + row[2]) / ratio));
                int bottom = Math.min(h, (int)((row[1] + row[3]) / ratio));
                if (x >= right || y >= bottom) continue;
                JSONObject face = new JSONObject().put("confidence", row[14])
                    .put("box", new JSONArray(new int[]{x, y, right, bottom}));
                if (classify) {
                    double score = classify(frame, x, y, right - x, bottom - y);
                    face.put("mask", score).put("bare", 1 - score);
                }
                faces.put(face);
            }
            return new JSONObject().put("faces", faces).put("ms", (System.nanoTime() - start) / 1000000);
        } finally {
            rows.release();
            rgba.release();
            bgr.release();
            frame.recycle();
        }
    }

    void close() throws OrtException { session.close(); }
}
