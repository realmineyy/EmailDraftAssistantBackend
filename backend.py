import secrets
from flask import Flask, request, jsonify

app = Flask(__name__)

# Simple in-memory license store (replace with DB for production)
LICENSE_DB = {}

@app.route("/validate-license", methods=["POST"])
def validate_license():
    key = request.json.get("license_key", "").strip()
    if key in LICENSE_DB:
        return jsonify({"valid": True})
    return jsonify({"valid": False})

@app.route("/generate-license", methods=["POST"])
def generate_license():
    email = request.json.get("email", "").strip()
    if not email:
        return jsonify({"error": "Missing email"}), 400

    key = secrets.token_hex(8).upper()
    LICENSE_DB[key] = email
    return jsonify({"license_key": key})

@app.route("/stripe-webhook", methods=["POST"])
def stripe_webhook():
    import stripe, os, requests
    stripe.api_key = os.environ.get("STRIPE_SECRET")
    endpoint_secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
    payload = request.data
    sig_header = request.headers.get("Stripe-Signature")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except Exception as e:
        return str(e), 400

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        email = session.get("customer_email")
        if email:
            requests.post(f"{os.environ.get('BASE_URL')}/generate-license", json={"email": email})

    return jsonify({"status": "success"}), 200

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
