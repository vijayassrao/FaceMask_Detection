#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK}"
tools="$ANDROID_HOME/build-tools/35.0.0"
platform="$ANDROID_HOME/platforms/android-35/android.jar"
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
mkdir -p "$out"/{assets,classes,lib}
cp -r static "$out/assets/"
cp android/*.txt "$out/assets/"
cp models/{mask-int8,yunet}.onnx "$out/assets/"
for lib in cv ort; do
  if [[ "$lib" == cv ]]; then
    path=org/opencv/opencv/4.12.0/opencv-4.12.0.aar
  else
    path=com/microsoft/onnxruntime/onnxruntime-android/1.22.0/onnxruntime-android-1.22.0.aar
  fi
  if [[ -n "${AAR_DIR:-}" ]]; then
    cp "$AAR_DIR/$lib.aar" "$out/$lib.aar"
  else
    curl -fsSL "https://repo.maven.apache.org/maven2/$path" -o "$out/$lib.aar"
  fi
  digest=f71846a313388d9da667a59be1e921669fcf792d1ba264b3898253ca789bc3f0
  if [[ "$lib" == ort ]]; then digest=04a4617a9c797cf49225595e45b5546081cb34c86ac817581141577d3b7dbfe2; fi
  echo "$digest  $out/$lib.aar" | sha256sum -c -
  unzip -p "$out/$lib.aar" classes.jar > "$out/$lib.jar"
  unzip -q "$out/$lib.aar" 'jni/arm64-v8a/*' -d "$out"
done
mv "$out/jni/arm64-v8a" "$out/lib/"
compiler=(javac -source 8 -target 8)
if [[ -n "${ECJ:-}" ]]; then compiler=(java -jar "$ECJ" -8 -proc:none); fi
"${compiler[@]}" -encoding UTF-8 -classpath "$platform:$out/cv.jar:$out/ort.jar" -d "$out/classes" android/*.java
"$tools/d8" --min-api 29 --lib "$platform" --output "$out" "$out"/classes/com/vijayassrao/maskscope/*.class "$out"/{cv,ort}.jar
"$tools/aapt" package -f -M android/AndroidManifest.xml -S android/res -I "$platform" -A "$out/assets" -F "$out/app.apk"
(cd "$out" && zip -qr app.apk classes.dex lib)
"$tools/zipalign" -P 16 -f 4 "$out/app.apk" "$out/aligned.apk"
export STOREPASS="${STOREPASS:-android}"
key="${KEYSTORE:-$HOME/.android/maskscope-test.jks}"
if [[ ! -f "$key" ]]; then
  mkdir -p "$(dirname "$key")"
  keytool -genkeypair -keystore "$key" -alias maskscope -storepass android -keypass android -keyalg RSA -keysize 3072 -validity 3650 -dname 'CN=MaskScope Test'
fi
"$tools/apksigner" sign --ks "$key" --ks-pass env:STOREPASS --out MaskScope-Live-v2.1.apk "$out/aligned.apk"
"$tools/apksigner" verify --verbose MaskScope-Live-v2.1.apk
