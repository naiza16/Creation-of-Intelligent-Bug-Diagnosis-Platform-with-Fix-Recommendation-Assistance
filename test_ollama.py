import requests


OLLAMA_URL = "http://localhost:11434/api/generate"


prompt = """
You are a software bug analysis assistant.

Analyze this bug briefly:

Payment API is returning a 500 Internal Server Error.
Users are unable to complete payments during checkout.

Exception:
java.lang.NullPointerException: user is null

Failure point:
PaymentService.processPayment(PaymentService.java:128)

Environment:
Production
"""


response = requests.post(
    OLLAMA_URL,
    json={
        "model": "gemma3:4b",
        "prompt": prompt,
        "stream": False,
    },
    timeout=120,
)

response.raise_for_status()

data = response.json()

print("\n===== GEMMA RESPONSE =====\n")
print(data["response"])