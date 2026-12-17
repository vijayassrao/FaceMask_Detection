// Dedicated worker. Only model assets and the runtime cross the network.
const runtime = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/";
const weights =
  "https://raw.githubusercontent.com/vijayassrao/FaceMask_Detection/web-models/";
importScripts(runtime + "ort.wasm.min.js");
ort.env.wasm.numThreads = 1;
ort.env.wasm.wasmPaths = runtime;
const models = {};
async function session(name) {
  if (models[name]) return models[name];
  postMessage({
    loading:
      name === "yunet"
        ? "Loading face detector…"
        : "Loading mask model (85 MiB)…",
  });
  const response = await fetch(weights + name + ".onnx", {
    cache: "force-cache",
  });
  if (!response.ok) throw Error("Model download failed");
  return (models[name] = await ort.InferenceSession.create(
    new Uint8Array(await response.arrayBuffer()),
    { executionProviders: ["wasm"] },
  ));
}
function pixels(ctx, size, bgr) {
  const count = size * size;
  const rgba = ctx.getImageData(0, 0, size, size).data;
  const channels = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    for (let c = 0; c < 3; c++) {
      const v = rgba[i * 4 + (bgr ? 2 - c : c)];
      channels[c * count + i] = bgr ? v : v / 127.5 - 1;
    }
  }
  return new ort.Tensor("float32", channels, [1, 3, size, size]);
}
function overlap(a, b) {
  const w = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]));
  const h = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
  const area = (box) => (box[2] - box[0]) * (box[3] - box[1]);
  return (w * h) / (area(a) + area(b) - w * h);
}
// Decode the three YuNet feature maps, remove padding and suppress duplicates.
function decode(outputs, scale, width, height, threshold) {
  const candidates = [];
  for (const stride of [8, 16, 32]) {
    const cls = outputs["cls_" + stride].data,
      obj = outputs["obj_" + stride].data;
    const box = outputs["bbox_" + stride].data;
    const cols = 640 / stride;
    for (let i = 0; i < cls.length; i++) {
      const confidence = Math.sqrt(Math.max(0, cls[i] * obj[i]));
      if (confidence < threshold) continue;
      const x = (((i % cols) + box[4 * i]) * stride) / scale;
      const y = ((Math.floor(i / cols) + box[4 * i + 1]) * stride) / scale;
      const w = (Math.exp(box[4 * i + 2]) * stride) / scale,
        h = (Math.exp(box[4 * i + 3]) * stride) / scale;
      const left = Math.max(0, Math.floor(x - w / 2)),
        top = Math.max(0, Math.floor(y - h / 2));
      const right = Math.min(width, Math.floor(x + w / 2)),
        bottom = Math.min(height, Math.floor(y + h / 2));
      if (right > left && bottom > top)
        candidates.push({ confidence, box: [left, top, right, bottom] });
    }
  }
  const faces = [];
  for (const f of candidates.sort((a, b) => b.confidence - a.confidence)) {
    if (faces.every((other) => overlap(f.box, other.box) < 0.3)) faces.push(f);
    if (faces.length === 32) break;
  }
  return faces.sort((a, b) => a.box[0] - b.box[0]);
}
const detectorCanvas = new OffscreenCanvas(640, 640).getContext("2d", {
  willReadFrequently: true,
});
const crop = new OffscreenCanvas(224, 224).getContext("2d", {
  willReadFrequently: true,
});
onmessage = async ({ data: { image, threshold, mode } }) => {
  try {
    const detector = await session("yunet");
    const start = performance.now();
    const scale = Math.min(640 / image.width, 640 / image.height);
    detectorCanvas.fillStyle = "black";
    detectorCanvas.fillRect(0, 0, 640, 640);
    detectorCanvas.drawImage(
      image,
      0,
      0,
      image.width * scale,
      image.height * scale,
    );
    const output = await detector.run({
      input: pixels(detectorCanvas, 640, true),
    });
    const faces = decode(output, scale, image.width, image.height, threshold);
    let elapsed = performance.now() - start;
    if (faces.length && mode === "mask") {
      const classifier = await session("mask-int8");
      const begin = performance.now();
      for (const f of faces) {
        const [x, y, r, b] = f.box;
        crop.drawImage(image, x, y, r - x, b - y, 0, 0, 224, 224);
        const { logits } = await classifier.run({
          pixels: pixels(crop, 224, false),
        });
        f.mask = 1 / (1 + Math.exp(logits.data[1] - logits.data[0]));
        f.bare = 1 - f.mask;
      }
      elapsed += performance.now() - begin;
    }
    postMessage({ faces, ms: Math.round(elapsed) });
  } catch (e) {
    console.error(e);
    postMessage({ error: true });
  } finally {
    image.close();
  }
};
