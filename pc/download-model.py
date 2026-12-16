#!/usr/bin/env python3
"""Vosk small English model download (free, ~40MB, ek dafa)."""
import os, urllib.request, zipfile, shutil
URL = "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
here = os.path.dirname(os.path.abspath(__file__))
zip_path = os.path.join(here, "model.zip")
print("Model download ho raha hai (~40MB)...")
urllib.request.urlretrieve(URL, zip_path)
with zipfile.ZipFile(zip_path) as z:
    z.extractall(here)
src = os.path.join(here, "vosk-model-small-en-us-0.15")
dst = os.path.join(here, "model")
if os.path.isdir(dst):
    shutil.rmtree(dst)
os.rename(src, dst)
os.remove(zip_path)
print("Model tayyar:", dst)
