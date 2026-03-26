import requests
import logging


class GptService:
    # model = "google/gemma-3-4b"
    # model = "zai-org/glm-4.7-flash"
    model = "openai/gpt-oss-20b"
    url = "http://localhost:1234/v1/chat/completions"
    headers = {"Content-Type": "application/json"}
    temperature = 1
    max_tokens = 250

    @classmethod
    def get_response(cls, history: list):
        request_json = {
            "model": cls.model,
            "messages": history,
            "temperature": cls.temperature,
            "max_tokens": cls.max_tokens,
        }
        response = requests.post(url=cls.url, headers=cls.headers, json=request_json)
        if not response.ok:
            logging.getLogger(__name__).error(
                f"GPTService received status code {response.status_code}, quitting"
            )
            raise Exception(f"GPTService received status code {response.status_code}")
        return response.json()["choices"][0]["message"]["content"]
