import time


class TtsService:
    @staticmethod
    def generate(voice, text) -> str:
        time.sleep(2)
        return f"[{voice}] {text}"
