# recorder.py
import subprocess
import uuid
import time
import os

MIC_DEVICE = "plughw:3,0"

def record_audio(duration=5):
    filename = f"/tmp/input_{uuid.uuid4().hex}.wav"
    time.sleep(1.2)  # mic warm-up
    cmd = [
        "arecord",
        "-D", MIC_DEVICE,
        "-f", "S16_LE",
        "-c1",
        "-r16000",
        "-d", str(duration),
        filename
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not os.path.exists(filename) or os.path.getsize(filename) < 1000:
            print("[recorder] Recording failed or empty")
            return ""
        return filename
    except Exception as e:
        print(f"[recorder] Error: {e}")
        return ""

def cleanup(filepath: str):
    try:
        os.remove(filepath)
    except:
        pass
