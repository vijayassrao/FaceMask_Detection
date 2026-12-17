"""Generate a standalone GitHub Pages folder from the shared interface."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parent.parent
source = root / "static"
site = root / "site"
site.mkdir(exist_ok=True)
for name in ("campus.jpg", "style.css"):
    shutil.copyfile(source / name, site / name)
shutil.copyfile(root / "web/inference.js", site / "inference.js")

html = (source / "index.html").read_text().replace("/static/", "./")
html = html.replace('id="network"', 'hidden id="network"')
html = html.replace('<div class="layout">', '''
<div class="downloads">
<span>Runs in this browser. The first mask check loads about 100 MB of models and runtime.</span>
<a href="https://github.com/vijayassrao/FaceMask_Detection/releases/latest/download/MaskScope-Desktop.zip">Desktop ZIP</a>
<a href="https://github.com/vijayassrao/FaceMask_Detection/releases/latest/download/MaskScope-Live-v2.1.apk">Android APK</a>
</div>
<div class="layout">''')
html = html.replace("Use a built-in camera, a connected webcam or a compatible IP feed.",
                    "Use the desktop tool for network streams.")
a = html.index("<summary>Connect an IP camera or dashcam")
b = html.index("</details>", a)
html = html[:a] + """<summary>Connect an IP camera or dashcam</summary>
<span hidden class="platformFormats"></span><p>For RTSP or MJPEG, download the desktop ZIP below the source controls and follow its README. Android also supports MJPEG. In this browser, choose a webcam or upload a dashcam recording.</p>
<button data-jump="movie">Find video upload</button>""" + html[b:]
(site / "index.html").write_text(html)
with (site / "style.css").open("a") as out:
    out.write("""
.downloads{display:flex;flex-wrap:wrap;gap:14px;margin:0 0 18px;font-size:13px;color:var(--muted)}
.downloads span{margin-right:auto}
.downloads a{font-weight:650}
""")

js = (source / "app.js").read_text().replace("/static/campus.jpg", "./campus.jpg")
a = js.index("async function infer(")
b = js.index("// A single in-flight", a)
js = js[:a] + """
let worker;
async function infer(frame){
 const image=await createImageBitmap(frame);
 if(!worker)worker=new Worker("./inference.js");
 return new Promise((resolve,reject)=>{
  worker.onmessage=({data})=>{
   if(data.loading)message(data.loading);
   else if(data.error)reject(Error("Model unavailable"));
   else resolve(data);
  };
  worker.onerror=()=>{worker.terminate();worker=null;reject(Error("Worker failed"))};
  worker.postMessage({image,threshold:$("threshold").value/100,mode},[image]);
 });
}
""" + js[b:]
js = js.replace("Analysis failed. Check the model and retry.",
                "Check the connection and use a current browser. Try Count only for a smaller download.")
js = js.replace("Open the app on localhost or 127.0.0.1.", "Use the HTTPS site in a regular browser tab.")
js += """
$("details").querySelectorAll("p")[3].textContent="This demo runs YuNet and the quantized mask classifier inside your browser. Video and images stay on your device. Only runtime and model files are fetched.";
"""
(site / "app.js").write_text(js)
