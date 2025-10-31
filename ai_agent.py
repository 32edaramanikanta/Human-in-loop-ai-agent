# ai_agent.py
from firebase_service import find_in_kb, create_help_request
import firebase_service
import threading
import time

# Simulated knowledge base cached locally (we still check Firestore via find_in_kb)
# But use find_in_kb for persistence.

def handle_incoming_call(question, customer_id=None):
    """
    Simulated incoming call handler.
    Returns a dict with action and message.
    """
    print(f"[AI] Incoming question from {customer_id or 'caller'}: \"{question}\"")
    # 1) Check KB
    kb_hit = find_in_kb(question)
    if kb_hit:
        answer = kb_hit.get("answer")
        print(f"[AI] I know this. Answering caller: {answer}")
        # Simulate sending to caller (console)
        notify_caller(customer_id, answer)
        return {"action": "answered", "answer": answer}
    # 2) No match -> escalate
    print("[AI] I don't know the answer. Let me check with my supervisor and get back to you.")
    # Simulate telling caller
    notify_caller(customer_id, "Let me check with my supervisor and get back to you.")
    # Create help request in DB
    req_id = create_help_request(question, customer_id=customer_id)
    # Simulate notifying supervisor (console or webhook)
    simulate_notify_supervisor(req_id, question)
    return {"action": "escalated", "request_id": req_id}

def notify_caller(customer_id, message):
    # Here we simulate sending a text/voice message back to the caller
    print(f"[NOTIFY CUSTOMER] To {customer_id or 'sim_call'}: {message}")

def simulate_notify_supervisor(request_id, question):
    # Simulate a text/console notifying supervisor
    print(f"[NOTIFY SUPERVISOR] Hey, I need help answering: \"{question}\" (request_id={request_id})")
