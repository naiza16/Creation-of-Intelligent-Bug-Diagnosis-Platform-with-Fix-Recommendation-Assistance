import requests


class OllamaClient:
    """
    Client for communicating with the local Ollama server.
    """

    def __init__(
        self,
        model: str = "gemma3:4b",
        base_url: str = "http://localhost:11434",
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")

    def generate(
        self,
        prompt: str,
        timeout: int = 300,
    ) -> str:
        """
        Send a prompt to Ollama and return
        the generated model response.
        """

        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_predict": 500,
                },
            },
            timeout=timeout,
        )

        response.raise_for_status()

        data = response.json()

        return data["response"].strip()