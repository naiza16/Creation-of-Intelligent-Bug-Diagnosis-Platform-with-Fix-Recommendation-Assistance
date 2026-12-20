
# File: app/ai/ollama_client.py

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
                "format": "json",
                "options": {
                    "temperature": 0.1,
                    "num_predict": 1200,
                },
            },
            timeout=timeout,
        )

        response.raise_for_status()

        data = response.json()

        generated_text = data.get("response", "").strip()

        print("\n========== OLLAMA DEBUG ==========")
        print("Model:", self.model)
        print("Done:", data.get("done"))
        print("Done reason:", data.get("done_reason"))
        print("Prompt evaluation count:", data.get("prompt_eval_count"))
        print("Generated token count:", data.get("eval_count"))
        print("\nGenerated response:")
        print(generated_text)
        print("\n==================================\n")

        return generated_text
