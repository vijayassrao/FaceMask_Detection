package com.vijayassrao.maskscope;

import android.Manifest;
import android.app.Activity;
import android.content.*;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import android.util.Base64;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;
import java.util.concurrent.*;

public final class MainActivity extends Activity {
    private static final String ROOT = "https://appassets.androidplatform.net/";
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private WebView web;
    private Engine engine;
    private PermissionRequest pending;
    private ValueCallback<Uri[]> picker;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        setContentView(web);
        web.setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                         insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets;
        });
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(new Bridge(), "MaskAndroid");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
                if (req.getUrl().toString().equals("https://github.com/vijayassrao/FaceMask_Detection")) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, req.getUrl())); }
                    catch (ActivityNotFoundException ignored) { toast("No browser installed"); }
                }
                return true;
            }

            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                String url = req.getUrl().toString();
                if (url.startsWith(ROOT + "static/")) {
                    String path = url.substring(ROOT.length());
                    String type;
                    switch (path) {
                        case "static/index.html": type = "text/html"; break;
                        case "static/app.js": type = "application/javascript"; break;
                        case "static/style.css": type = "text/css"; break;
                        case "static/campus.jpg": type = "image/jpeg"; break;
                        default: return null;
                    }
                    try { return new WebResourceResponse(type, "UTF-8", getAssets().open(path)); }
                    catch (IOException ignored) { return null; }
                }
                return null;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest req) {
                if (!ROOT.equals(req.getOrigin().toString()) &&
                    !ROOT.equals(req.getOrigin().toString() + "/")) { req.deny(); return; }
                pending = req;
                if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED)
                    answerCamera(true);
                else requestPermissions(new String[]{Manifest.permission.CAMERA}, 1);
            }

            @Override public void onPermissionRequestCanceled(PermissionRequest req) {
                if (pending == req) pending = null;
            }

            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb,
                                                        FileChooserParams params) {
                if (picker != null) picker.onReceiveValue(null);
                picker = cb;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*")
                    .addCategory(Intent.CATEGORY_OPENABLE)
                    .putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"image/*", "video/*"});
                startActivityForResult(intent, 2);
                return true;
            }
        });
        web.loadUrl(ROOT + "static/index.html");
    }

    private void answerCamera(boolean allowed) {
        if (pending == null) return;
        if (allowed) pending.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
        else pending.deny();
        pending = null;
    }

    @Override public void onRequestPermissionsResult(int code, String[] names, int[] results) {
        if (code == 1) answerCamera(results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED);
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code == 2 && picker != null) {
            Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
            picker.onReceiveValue(uri != null && "content".equals(uri.getScheme()) ? new Uri[]{uri} : null);
            picker = null;
        }
    }

    private void toast(String text) {
        runOnUiThread(() -> Toast.makeText(this, text, Toast.LENGTH_SHORT).show());
    }

    public final class Bridge {
        @JavascriptInterface public void analyze(String jpeg, double threshold, boolean classify) {
            worker.execute(() -> {
                String json;
                try {
                    if (engine == null) engine = new Engine(getApplicationContext());
                    json = engine.analyze(jpeg, threshold, classify).toString();
                } catch (Exception | LinkageError e) {
                    android.util.Log.e("MaskScope", "Inference failed", e);
                    json = "{\"error\":true}";
                }
                String js = "window.receiveResult(" + json + ")";
                runOnUiThread(() -> { if (!isDestroyed()) web.evaluateJavascript(js, null); });
            });
        }

        @JavascriptInterface public void save(String ext, String base64) {
            if (!("png".equals(ext) || "csv".equals(ext))) return;
            worker.execute(() -> {
                ContentResolver resolver = getContentResolver();
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.DISPLAY_NAME, "MaskScope-" + System.currentTimeMillis() + "." + ext);
                values.put(MediaStore.MediaColumns.MIME_TYPE, "png".equals(ext) ? "image/png" : "text/csv");
                values.put(MediaStore.MediaColumns.IS_PENDING, 1);
                Uri uri = null;
                try {
                    uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                    if (uri == null) throw new IOException();
                    try (OutputStream out = resolver.openOutputStream(uri)) {
                        out.write(Base64.decode(base64, Base64.DEFAULT));
                    }
                    values.clear();
                    values.put(MediaStore.MediaColumns.IS_PENDING, 0);
                    resolver.update(uri, values, null, null);
                    toast("Saved to Downloads");
                } catch (Exception e) {
                    if (uri != null) resolver.delete(uri, null, null);
                    toast("Could not save file");
                }
            });
        }
    }

    @Override protected void onStop() {
        web.evaluateJavascript("if(typeof stream !== 'undefined' && stream) openSource()", null);
        super.onStop();
    }

    @Override protected void onDestroy() {
        web.destroy();
        worker.execute(() -> { if (engine != null) try { engine.close(); } catch (Exception ignored) {} });
        worker.shutdown();
        super.onDestroy();
    }
}
