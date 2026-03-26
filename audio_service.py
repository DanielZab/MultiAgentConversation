import time
import logging


class AudioService:
    @classmethod
    def speak(cls, audio_path: str):
        print(audio_path)
        time.sleep(5)
