#!/usr/bin/env bash
# Builds the Windows installer on Linux. Needs: makensis (nsis), curl, unzip, python3 with pip.
# Usage: build_installer.sh WORK_DIR   -> WORK_DIR/BassTabStudio-Setup-VERSION.exe
set -euo pipefail
VERSION=1.1.0
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=$(mkdir -p "$1" && cd "$1" && pwd)
STAGE=$WORK/stage
mkdir -p "$WORK/dl" "$WORK/wheels"
fetch() { # url file sha256
  [ -f "$WORK/dl/$2" ] || curl -fsSL "$1" -o "$WORK/dl/$2"
  echo "$3  $WORK/dl/$2" | sha256sum -c --quiet
}
MODELS=https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models
fetch $MODELS/kuielab_a_bass.onnx kuielab_a_bass.onnx 0c3e77b9963185b1ea6bb46a4b8924137d9370fc1ccdefec7b1b416ef550dcaa
fetch $MODELS/kuielab_b_bass.onnx kuielab_b_bass.onnx b4b7080fe501d0bece62076c5d4eda4d6590c5207ed78ec84a57bac0740a061d
fetch https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg python.zip 0eb85c2dfccccf1b17352de4c397f69194035b7d37149eacc16f1147d93de3b8
python3 -m pip download -q --no-deps --only-binary=:all: --platform win_amd64 --python-version 312 \
  -d "$WORK/wheels" numpy==2.5.5 onnxruntime==1.32.0 msvc-runtime==14.51.36231

rm -rf "$STAGE" && mkdir -p "$STAGE/models" "$STAGE/licenses"
unzip -q "$WORK/dl/python.zip" 'tools/*' -d "$WORK/stage"
mv "$STAGE/tools" "$STAGE/python"
PY=$STAGE/python
rm -rf "$PY"/{include,libs,Scripts,Tools} "$PY"/Lib/{test,idlelib,tkinter,turtledemo,ensurepip,venv,lib2to3,site-packages}
rm -f "$PY"/DLLs/{_tkinter.pyd,tcl86t.dll,tk86t.dll,_test*.pyd}
mkdir -p "$PY/Lib/site-packages"
for w in "$WORK"/wheels/{numpy,onnxruntime}-*.whl; do unzip -q "$w" -d "$PY/Lib/site-packages"; done
unzip -q -o -j "$WORK"/wheels/msvc_runtime-*.whl '*.dll' -d "$PY"
rm -rf "$PY"/Lib/site-packages/onnxruntime/{transformers,quantization,tools}
find "$PY/Lib/site-packages/numpy" -type d -name tests -prune -exec rm -rf {} +
cp "$WORK"/dl/*.onnx "$STAGE/models/"
cp "$HERE/app.py" "$HERE/separator.py" "$HERE/icon.ico" "$HERE/../index.html" "$STAGE/"
cp "$HERE/THIRD_PARTY.txt" "$STAGE/licenses/"
cp "$PY/LICENSE.txt" "$STAGE/licenses/python.txt"
cp "$PY/Lib/site-packages/onnxruntime/LICENSE" "$STAGE/licenses/onnxruntime.txt"
cp "$PY/Lib/site-packages/onnxruntime/ThirdPartyNotices.txt" "$STAGE/licenses/onnxruntime-third-party.txt"
OUT=$WORK/BassTabStudio-Setup-$VERSION.exe
makensis -V2 -DVERSION=$VERSION "-DSTAGE=$STAGE" "-DOUT=$OUT" "$HERE/installer.nsi"
ls -l "$OUT"; sha256sum "$OUT"
