# tts.py
import subprocess
import tempfile
import os
import re

PIPER_PATH = os.path.expanduser("~/piper/piper")
MODEL_PATH = os.path.expanduser("~/piper/en_US-lessac-medium.onnx")

def speak(text: str):
    if not text:
        return
    text = _clean(text)
    print(f"[tts] Speaking: '{text[:80]}{'...' if len(text) > 80 else ''}'")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
        wav_path = f.name

    try:
        cmd = f'echo "{text}" | {PIPER_PATH} --model {MODEL_PATH} --output-raw | aplay -r 22050 -f S16_LE -c 1 -t raw'
        subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[tts] Piper error: {e}")

def _clean(text: str) -> str:
    text = text.replace("₹", " rupees ")
    text = text.replace("★", "")
    text = text.replace("...", "")
    text = text.replace("&", " and ")
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


if __name__ == "__main__":
    speak("Hello! I am Nova, your voice shopping assistant.")
    speak("I found 5 options. Option 1: Atomic Habits, on Flipkart, at 135 rupees. Free delivery.")
    speak("Your cart total is 145 rupees.")
