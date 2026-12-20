from app.services.language_detector import detect_language

java_stack_trace = """
java.lang.NullPointerException: Cannot invoke method
at com.example.PaymentService.processPayment(PaymentService.java:128)
at com.example.PaymentController.pay(PaymentController.java:45)
"""

print("Detected Language:", detect_language(java_stack_trace))
