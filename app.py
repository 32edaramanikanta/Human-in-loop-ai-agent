# app.py
from flask import Flask, render_template, request, redirect, url_for, jsonify
import ai_agent
import firebase_service
from datetime import datetime
import os

app = Flask(__name__)

# Start timeout background worker
firebase_service.start_timeout_worker(poll_seconds=20)

@app.route("/")
def index():
    return render_template("dashboard.html", pending_requests=firebase_service.list_requests(status="pending"),
                                         resolved_requests=firebase_service.list_requests(status="resolved"),
                                         unresolved_requests=firebase_service.list_requests(status="unresolved"),
                                         learned = firebase_service.db.collection(firebase_service.KB_COL).order_by("created_at", direction=firebase_service.firestore.Query.DESCENDING).limit(50).stream())

# Endpoint to simulate receiving a call (POST JSON { "question": "...", "customer_id": "..." })
@app.route("/api/call", methods=["POST"])
def api_call():
    data = request.get_json() or {}
    question = data.get("question")
    customer_id = data.get("customer_id", "sim_call_1")
    if not question:
        return jsonify({"error": "question required"}), 400
    result = ai_agent.handle_incoming_call(question, customer_id)
    return jsonify(result), 200

# Supervisor view for a specific request
@app.route("/request/<req_id>", methods=["GET"])
def view_request(req_id):
    req = firebase_service.get_request(req_id)
    if not req:
        return "Request not found", 404
    return render_template("request_detail.html", req=req)

# Supervisor resolves request (form POST)
@app.route("/request/<req_id>/resolve", methods=["POST"])
def resolve(req_id):
    answer = request.form.get("answer")
    if not answer:
        return "Answer is required", 400
    firebase_service.resolve_request(req_id, answer, supervisor="supervisor_1")
    # Immediately notify caller (simulated)
    req = firebase_service.get_request(req_id)
    ai_agent.notify_caller(req.get("customer_id"), f"Thanks for waiting. Here's what I found: {answer}")
    return redirect(url_for("index"))

# Simple API to list requests (for frontend or testing)
@app.route("/api/requests")
def api_list():
    status = request.args.get("status")
    return jsonify(firebase_service.list_requests(status=status))

# Endpoint to submit call via simple form (demo)
@app.route("/call_form", methods=["GET","POST"])
def call_form():
    if request.method == "POST":
        q = request.form.get("question")
        cid = request.form.get("customer_id")
        ai_agent.handle_incoming_call(q, cid)
        return redirect(url_for("index"))
    return render_template("call_form.html")

if __name__ == "__main__":
    # Set Flask debug true for local testing but you can disable later
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
