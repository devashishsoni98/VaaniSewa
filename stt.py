# stt.py
import os
from groq import Groq
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

def speech_to_text(wav_path: str) -> str:
    if not wav_path or not os.path.exists(wav_path):
        print("[stt] WAV file not found.")
        return ""
    try:
        with open(wav_path, "rb") as f:
            result = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=f,
                language="en"
            )
        text = result.text.strip()
        print(f"[stt] Heard: '{text}'")
        return text
    except Exception as e:
        print(f"[stt] Error: {e}")
        return ""

if __name__ == "__main__":
    from recorder import record_audio, cleanup
    print("Speak something (5 seconds)...")
    path = record_audio(5)
    if path:
        text = speech_to_text(path)
        print(f"Transcription: '{text}'")
        cleanup(path)
    else:
        print("Recording failed.")
