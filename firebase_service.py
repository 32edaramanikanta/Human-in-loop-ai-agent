# firebase_service.py
import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime, timezone, timedelta
import threading
import time
import os

# Initialize Firebase Admin
def init_firebase():
    cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "serviceAccountKey.json")
    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    return firestore.client()

db = init_firebase()

REQUESTS_COL = "help_requests"
KB_COL = "knowledge_base"

# Create a help request
def create_help_request(question, customer_id=None):
    doc_ref = db.collection(REQUESTS_COL).document()
    now = datetime.now(timezone.utc)
    payload = {
        "question": question,
        "customer_id": customer_id or "sim_caller",
        "status": "pending",
        "created_at": now.isoformat(),
        "answered_at": None,
        "answer": None,
        "timeout_at": (now + timedelta(minutes=10)).isoformat()  # 10-minute timeout
    }
    doc_ref.set(payload)
    # Return generated id
    return doc_ref.id

# List requests by status
def list_requests(status=None, limit=100):
    coll = db.collection(REQUESTS_COL)
    if status:
        docs = coll.where("status", "==", status).order_by("created_at", direction=firestore.Query.DESCENDING).limit(limit).stream()
    else:
        docs = coll.order_by("created_at", direction=firestore.Query.DESCENDING).limit(limit).stream()
    return [ {**doc.to_dict(), "id": doc.id} for doc in docs ]

# Get a request
def get_request(req_id):
    doc = db.collection(REQUESTS_COL).document(req_id).get()
    if doc.exists:
        return {**doc.to_dict(), "id": doc.id}
    return None

# Resolve request with answer and link to KB
def resolve_request(req_id, answer, supervisor="supervisor_1"):
    now = datetime.now(timezone.utc).isoformat()
    req_ref = db.collection(REQUESTS_COL).document(req_id)
    req_ref.update({
        "status": "resolved",
        "answer": answer,
        "answered_at": now,
        "supervisor": supervisor
    })
    # Update knowledge base
    add_to_kb(get_request(req_id)["question"], answer)
    return True

# Mark unresolved (timeout)
def mark_unresolved(req_id, reason="timeout"):
    now = datetime.now(timezone.utc).isoformat()
    req_ref = db.collection(REQUESTS_COL).document(req_id)
    req_ref.update({
        "status": "unresolved",
        "unresolved_reason": reason,
        "answered_at": now
    })
    return True

# Knowledge base functions
def add_to_kb(question, answer):
    # Use normalized question as doc id (simple)
    key = question.strip().lower()
    kb_ref = db.collection(KB_COL).document()
    kb_ref.set({
        "question": question,
        "normalized": key,
        "answer": answer,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    return True

def find_in_kb(question):
    key = question.strip().lower()
    # Simple exact-match on 'normalized'
    docs = db.collection(KB_COL).where("normalized", "==", key).limit(1).stream()
    for doc in docs:
        return doc.to_dict()
    return None

# Background thread to check for timeouts
def start_timeout_worker(poll_seconds=30):
    def worker():
        while True:
            now = datetime.now(timezone.utc)
            docs = db.collection(REQUESTS_COL).where("status", "==", "pending").stream()
            for doc in docs:
                data = doc.to_dict()
                timeout_at = datetime.fromisoformat(data.get("timeout_at"))
                if now >= timeout_at:
                    print(f"[timeout worker] Request {doc.id} timed out. Marking unresolved.")
                    mark_unresolved(doc.id, reason="timeout")
                    # Optionally notify supervisor / escalate further
            time.sleep(poll_seconds)
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    return t
