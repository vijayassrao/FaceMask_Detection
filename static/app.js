"use strict";
const $ = (id) => document.getElementById(id);
const icons = {
  camera: "M3 6h12v12H3z M15 10l6-4v12l-6-4",
  upload: "M4 15v5h16v-5 M12 16V4m-5 5 5-5 5 5",
  download: "M4 15v5h16v-5 M12 4v11m-5-5 5 5 5-5",
  scan: "M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5m2-3h14",
  table: "M3 4h18v16H3z M3 10h18M10 10v10",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v5m0-9v.1",
  settings: "M3 7h5m4 0h9M3 17h10m4 0h4M8 5h4v4H8zM13 15h4v4h-4z",
  chart: "M4 19V9m7 10V4m7 15v-6",
  reset: "M3 4v6h6M4 10a8 8 0 1 1 1 7",
};
document
  .querySelectorAll("[data-i]")
  .forEach((el) =>
    el.insertAdjacentHTML(
      "afterbegin",
      `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[el.dataset.i]}"/></svg>`,
    ),
  );
const video = $("video"),
  view = $("view"),
  ctx = view.getContext("2d");
const palette = {
  Mask: "#087b63",
  "No mask": "#c64632",
  Review: "#966206",
  Face: "#2368b7",
};
let mode = "mask",
  media,
  stream,
  url,
  revision = 0,
  generation = 0,
  result,
  running = false,
  pending = false;
const mobile = window.MaskAndroid;
if (mobile)
  $("details").querySelectorAll("p")[3].textContent =
    "The phone processes frames locally with an INT8 classifier. Exports are saved to Downloads.";
$("about").onclick = () => $("details").showModal();
function message(text) {
  $("status").textContent = text;
}
function clear() {
  result = null;
  ctx.clearRect(0, 0, view.width, view.height);
  $("save").disabled = $("csv").disabled = true;
  $("stats").replaceChildren();
  $("meter").replaceChildren();
  $("total").textContent = "–";
  $("latency").textContent = $("size").textContent = "";
}
function release() {
  generation++;
  pending = false;
  if (stream) stream.getTracks().forEach((t) => t.stop());
  video.onended = video.onerror = video.onseeked = null;
  video.pause();
  video.srcObject = null;
  video.removeAttribute("src");
  video.load();
  if (url) URL.revokeObjectURL(url);
  url = media = stream = null;
  $("playback").hidden = true;
  $("camera").textContent = "Start camera";
  $("camera").insertAdjacentHTML("afterbegin", cameraIcon);
}
const cameraIcon = $("camera").firstElementChild.outerHTML;
function fail(text) {
  release();
  clear();
  message(text);
}
async function openSource(file, camera = false) {
  release();
  clear();
  message("Loading…");
  const id = generation;
  $("source").textContent = camera ? "Camera" : file?.name || "Campus sample";
  try {
    if (file) url = URL.createObjectURL(file);
    if (camera || file?.type.startsWith("video/")) {
      if (camera) {
        const incoming = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "user" },
          audio: false,
        });
        if (id !== generation) {
          incoming.getTracks().forEach((t) => t.stop());
          return;
        }
        stream = incoming;
        video.srcObject = stream;
        stream.getVideoTracks()[0].onended = () => {
          if (id === generation) fail("Camera disconnected");
        };
      } else video.src = url;
      await video.play();
      if (id !== generation) return;
      media = video;
      $("playback").hidden = false;
      $("seek").hidden = camera;
      $("play").textContent = "Pause";
      if (camera) $("camera").textContent = "Stop camera";
      video.onended = () => {
        $("play").textContent = "Replay";
        schedule();
      };
      video.onseeked = schedule;
      video.onerror = () => fail("Cannot read video");
    } else {
      const image = new Image();
      image.src = url || "/static/campus.jpg";
      await image.decode();
      if (id !== generation) return;
      media = image;
    }
    schedule();
  } catch (e) {
    if (id === generation)
      fail(
        camera
          ? "Camera unavailable. Check permissions."
          : "Cannot open file. Try JPEG, PNG or MP4.",
      );
  }
}
function classify(face) {
  if (face.mask === undefined) return "Face";
  if (Math.max(face.mask, face.bare) < 0.8) return "Review";
  return face.mask > face.bare ? "Mask" : "No mask";
}
function draw() {
  if (!result) return;
  const { frame, faces, ms } = result;
  view.width = frame.width;
  view.height = frame.height;
  ctx.drawImage(frame, 0, 0);
  const totals =
    mode === "count" ? { Face: 0 } : { Mask: 0, "No mask": 0, Review: 0 };
  const font = Math.max(10, Math.round(view.width / 55));
  ctx.font = "bold " + font + "px sans-serif";
  ctx.lineWidth = Math.max(2, font / 6);
  for (const f of faces) {
    const [x, y, x2, y2] = f.box,
      w = x2 - x,
      h = y2 - y;
    const label = classify(f);
    totals[label]++;
    if ($("privacy").checked) {
      const tiny = document.createElement("canvas");
      tiny.width = 7;
      tiny.height = 8;
      tiny.getContext("2d").drawImage(frame, x, y, w, h, 0, 0, 7, 8);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(tiny, x, y, w, h);
    }
    if (!$("labels").checked) continue;
    const score =
      f.mask === undefined ? f.confidence : Math.max(f.mask, f.bare);
    const text = label + " " + Math.round(100 * score) + "%";
    const width = ctx.measureText(text).width + font;
    const left = Math.max(
        0,
        Math.min(view.width - width, x - ctx.lineWidth / 2),
      ),
      top = Math.max(0, y - font * 1.65);
    ctx.fillStyle = ctx.strokeStyle = palette[label];
    ctx.strokeRect(x, y, w, h);
    ctx.fillRect(left, top, width, font * 1.7);
    ctx.fillStyle = "white";
    ctx.fillText(text, left + font / 2, top + font * 1.2);
  }
  $("total").textContent = faces.length;
  $("latency").textContent = ms + " ms";
  $("size").textContent = view.width + " × " + view.height;
  $("stats").replaceChildren();
  $("meter").replaceChildren();
  for (const [name, n] of Object.entries(totals)) {
    const color = palette[name];
    if (n)
      $("meter").insertAdjacentHTML(
        "beforeend",
        `<div style="flex:${n};background:${color}"></div>`,
      );
    $("stats").insertAdjacentHTML(
      "beforeend",
      `<div class="row"><i class="dot" style="background:${color}"></i>${name}<span>${n}</span></div>`,
    );
  }
  $("save").disabled = $("csv").disabled = false;
  message(
    faces.length >= 32
      ? "32-face limit"
      : !faces.length
        ? "No faces found"
        : media === video && !video.paused
          ? "Live"
          : "Analysed",
  );
}
async function infer(frame) {
  const threshold = $("threshold").value / 100;
  if (mobile) {
    return new Promise((resolve, reject) => {
      window.receiveResult = (data) =>
        data.error ? reject(Error(data.error)) : resolve(data);
      mobile.analyze(
        frame.toDataURL("image/jpeg", 0.93).split(",")[1],
        threshold,
        mode === "mask",
      );
    });
  }
  const body = await new Promise((resolve) =>
    frame.toBlob(resolve, "image/jpeg", 0.93),
  );
  const response = await fetch(
    "/analyze?mode=" + mode + "&threshold=" + threshold,
    { method: "POST", body },
  );
  if (!response.ok) throw Error("Analysis failed");
  return response.json();
}
// A single in-flight frame prevents video queues and stale overlays.
async function schedule() {
  if (!media) return;
  if (running) {
    pending = true;
    return;
  }
  running = true;
  pending = false;
  const id = generation;
  const settings = revision;
  try {
    const w = media.videoWidth || media.naturalWidth,
      h = media.videoHeight || media.naturalHeight;
    const ratio = Math.min(1, 1440 / Math.max(w, h));
    const frame = document.createElement("canvas");
    frame.width = Math.max(1, Math.round(w * ratio));
    frame.height = Math.max(1, Math.round(h * ratio));
    frame.getContext("2d").drawImage(media, 0, 0, frame.width, frame.height);
    if (!result) message("Analysing…");
    const time = media === video ? video.currentTime : 0;
    const data = await infer(frame);
    if (id !== generation || settings !== revision) return;
    result = { frame, time, ...data };
    draw();
    if (video.duration && Number.isFinite(video.duration))
      $("seek").value = (1000 * time) / video.duration;
  } catch (e) {
    if (id === generation) fail("Analysis failed. Check the model and retry.");
  } finally {
    running = false;
    if (pending) schedule();
    else if (media === video && !video.paused)
      setTimeout(() => {
        if (generation === id && !video.paused) schedule();
      }, 50);
  }
}
$("upload").onclick = () => $("file").click();
$("file").onchange = (e) => {
  if (e.target.files.length) openSource(e.target.files[0]);
  e.target.value = "";
};
$("stage").ondragover = (e) => e.preventDefault();
$("stage").ondrop = (e) => {
  e.preventDefault();
  if (e.dataTransfer.files.length) openSource(e.dataTransfer.files[0]);
};
$("camera").onclick = () => (stream ? openSource() : openSource(null, true));
$("stop").onclick = $("demo").onclick = () => openSource();
$("play").onclick = async () => {
  if (video.paused) {
    await video.play();
    $("play").textContent = "Pause";
    schedule();
  } else {
    video.pause();
    $("play").textContent = "Resume";
    schedule();
  }
};
$("seek").onchange = (e) => {
  if (Number.isFinite(video.duration))
    video.currentTime = (video.duration * e.target.value) / 1000;
};
function recheck() {
  revision++;
  if (media) {
    clear();
    schedule();
  }
}
for (const key of ["mask", "count"])
  $(key).onclick = () => {
    mode = key;
    for (const id of ["mask", "count"])
      $(id).setAttribute("aria-pressed", id === mode);
    recheck();
  };
$("threshold").oninput = (e) => ($("value").textContent = e.target.value + "%");
$("threshold").onchange = recheck;
$("privacy").onchange = () => {
  $("warning").hidden = !$("privacy").checked;
  draw();
};
$("labels").onchange = draw;
function download(ext, data) {
  if (mobile) {
    mobile.save(ext, data.split(",")[1]);
    return;
  }
  const a = document.createElement("a");
  a.href = data;
  a.download = "maskscope-" + Date.now() + "." + ext;
  a.click();
}
$("save").onclick = () => download("png", view.toDataURL());
$("csv").onclick = () => {
  const rows = [
    "seconds,left,top,right,bottom,face_score,label,mask_score,no_mask_score",
  ];
  for (const f of result.faces)
    rows.push(
      [
        result.time.toFixed(3),
        ...f.box,
        f.confidence,
        classify(f),
        f.mask,
        f.bare,
      ].join(","),
    );
  download("csv", "data:text/csv;base64," + btoa(rows.join("\n")));
};
window.addEventListener("pagehide", release);
document.addEventListener("visibilitychange", () => {
  if (document.hidden && stream) openSource();
});
openSource();
