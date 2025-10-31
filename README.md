# Human-in-the-Loop AI Supervisor (Flask + Firebase)

## Overview
Small demo that simulates an AI receptionist that escalates unknown questions to a human supervisor, who can answer via a simple UI. Answers are added to a Firestore knowledge base for future automatic responses.

## Requirements
- Python 3.10+
- Firebase project with **Firestore** enabled
- Service account JSON file from Firebase (save as `serviceAccountKey.json` in project root)

## Setup
1. Create & enable Firestore in your Firebase project.
2. Create a service account (Project → Service accounts → Create key) and download JSON. Save it as `serviceAccountKey.json` in the project root.
3. (Optional) Set environment variable:
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/serviceAccountKey.json"

or place file in project root (the code default uses `serviceAccountKey.json`).
4. Install deps:
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
5. Run the Flask app:
6. Open `http://localhost:5000` in your browser.

## How to use
- Simulate a call using the "Simulate a Call" form. Enter a question.
- If the question exists in the KB, the AI replies immediately (console + simulated text).
- If not, the AI creates a pending help request and prints a supervisor notification to the console.
- Open the Supervisor panel (`/`) and you'll see pending requests. Click a request to view and answer it.
- Submitting an answer:
- Updates request status to `resolved`
- Adds the Q→A to the knowledge base
- AI immediately notifies the caller (console output)

## Data model decisions
- **help_requests** collection fields:
- `question, customer_id, status, created_at, timeout_at, answer, answered_at, supervisor`
- **knowledge_base** collection fields:
- `question, normalized, answer, created_at`
- **Timeout**: Requests get a `timeout_at` (10 minutes default). Background worker marks timed-out requests as `unresolved`.
- **Normalization**: We normalize question by simple `lower().strip()` for exact-match lookups. For production you'd use fuzzy matching / embeddings.

## Extensibility / Next steps
- Replace Firestore exact match with embeddings (OpenAI/HF) for fuzzy KB lookup.
- Integrate Twilio (or LiveKit) to handle real calls and SMS.
- Add authentication to the supervisor UI.
- Improve KB structure (intent, confidence, source, TTL).

## Notes
- All notifications are simulated via `print()` calls; replace with webhooks/Twilio as needed.
