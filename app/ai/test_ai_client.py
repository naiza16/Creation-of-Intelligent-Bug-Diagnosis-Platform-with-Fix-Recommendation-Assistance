from app.ai.ollama_client import OllamaClient


client = OllamaClient()


prompt = """
You are a software bug diagnosis assistant.

Analyze this bug:

Payment API is returning a 500 Internal Server Error.

Exception:
java.lang.NullPointerException: user is null

Failure point:
PaymentService.processPayment(PaymentService.java:128)

Environment:
Production

Give a short explanation of the likely root cause.
"""


result = client.generate(prompt)

print("\n===== GEMMA RESPONSE =====\n")
print(result)