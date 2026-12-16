"""Offline streaming voice input with Vosk (free, no API key, no 10-min limit).

Streaming partial results are the speed trick: a known command can fire as
soon as the partial transcript matches, without waiting for end-of-speech
silence detection the way batch recognizers (and demo agents) do.
Model: download once with download-model.py (~40 MB small English model;
Urdu commands are Roman-Urdu words spoken in English phonetics, which the
small model handles for the fixed command vocabulary).
"""
from __future__ import annotations
import json, os, queue

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "model")

def listen(on_command, model_dir: str = MODEL_DIR):
    import sounddevice as sd
    from vosk import Model, KaldiRecognizer
    if not os.path.isdir(model_dir):
        raise SystemExit("Model nahi mila. Pehle: python download-model.py")
    model = Model(model_dir)
    rec = KaldiRecognizer(model, 16000)
    q: "queue.Queue[bytes]" = queue.Queue()

    def cb(indata, frames, time_info, status):
        q.put(bytes(indata))

    print("Sun raha hoon... bolo (Ctrl+C = band)")
    with sd.RawInputStream(samplerate=16000, blocksize=4000, dtype="int16",
                           channels=1, callback=cb):
        last_partial = ""
        while True:
            data = q.get()
            if rec.AcceptWaveform(data):
                text = json.loads(rec.Result()).get("text", "").strip()
                if text:
                    on_command(text)
                last_partial = ""
            else:
                partial = json.loads(rec.PartialResult()).get("partial", "").strip()
                # Fire early on complete-looking known commands.
                if partial and partial != last_partial:
                    last_partial = partial
                    from .parser import parse
                    if parse(partial).kind in ("stop",) or \
                       (len(partial.split()) >= 2 and parse(partial).kind != "unknown"
                        and partial.split()[-1] in ("kholo", "karo", "enter", "ruko")):
                        on_command(partial)
                        rec.Reset()
                        last_partial = ""
