# main.py
from intent_router import route
from recorder import record_audio, cleanup
from stt import speech_to_text
from tts import speak
from session import session
from config import GREETING, ASSISTANT_NAME
import time
import sys

RECORD_SECONDS = 5

def main():
    print(f"\n{'='*50}")
    print(f"  {ASSISTANT_NAME} — Voice Shopping Assistant")
    print(f"{'='*50}\n")

    speak(GREETING)

    while True:
        try:
            print("\n[main] Listening...")

            wav_path = record_audio(RECORD_SECONDS)

            if not wav_path:
                speak("I couldn't hear anything. Please try again.")
                continue

            user_text = speech_to_text(wav_path)
            cleanup(wav_path)

            if not user_text or len(user_text.strip()) < 2:
                speak("I didn't catch that. Please say something.")
                continue

            response = route(user_text)

            # Sleep command
            if response == "__SLEEP__":
                speak("Going to sleep. Goodbye!")
                print("[main] Sleep command received. Exiting.")
                sys.exit(0)

            speak(response)

            if session.state == "checked_out":
                time.sleep(1)
                session.reset()
                speak(GREETING)

        except KeyboardInterrupt:
            print("\n[main] Stopped.")
            speak("Goodbye!")
            sys.exit(0)

        except Exception as e:
            print(f"[main] Error: {e}")
            speak("Something went wrong. Let me start over.")
            session.reset()
            time.sleep(1)

if __name__ == "__main__":
    main()
