import json
import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "portfolio_data.json")
ADMIN_PASSCODE = os.environ.get("ADMIN_PASSCODE", "1729")

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))


def default_data():
    return {
        "profile": {
            "name": "Nived Varma V M",
            "role": "Full-Stack Developer & CSE Student",
            "location": "Chennai & Kerala, India",
            "bio": "Building interactive web applications, backend systems, and developer tools with clean engineering and modern interfaces.",
            "skills": ["Python", "Flask", "FastAPI", "JavaScript", "PostgreSQL", "Git"]
        },
        "certifications": [
            {
                "id": "cert-1",
                "title": "Cloud Computing & Backend Foundations",
                "issuer": "Technical Training Program",
                "year": "2026"
            }
        ],
        "experience": [
            {
                "id": "exp-1",
                "role": "Software & Full-Stack Builder",
                "organization": "Academic & Hackathon Projects",
                "period": "2025 - Present",
                "summary": "Designed and implemented web apps, APIs, and interactive frontends."
            }
        ],
        "messages": []
    }


def save_data(data):
    temp_file = DATA_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, DATA_FILE)


def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = f.read().strip()
        if not raw:
            data = default_data()
            save_data(data)
            return data
        data = json.loads(raw)
        if not isinstance(data, dict):
            data = default_data()
            save_data(data)
            return data
        defaults = default_data()
        for key, value in defaults.items():
            if key not in data:
                data[key] = value
        return data
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        data = default_data()
        save_data(data)
        return data


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/admin")
def admin():
    return render_template("admin.html")


@app.route("/api/portfolio", methods=["GET"])
def get_portfolio():
    data = load_data()
    public_payload = {
        "profile": data.get("profile", {}),
        "certifications": data.get("certifications", []),
        "experience": data.get("experience", [])
    }
    return jsonify(public_payload)


@app.route("/api/messages", methods=["POST"])
def post_message():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip()
    message = (payload.get("message") or "").strip()

    if not name or not message:
        return jsonify({"ok": False, "error": "Name and message are required."}), 400

    data = load_data()
    entry = {
        "id": f"msg-{int(datetime.utcnow().timestamp() * 1000)}",
        "name": name,
        "email": email,
        "message": message,
        "created_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    }
    data["messages"].insert(0, entry)
    save_data(data)
    return jsonify({"ok": True, "message": "Message sent successfully."}), 201


def _authorized(req):
    auth_header = req.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "").strip()
    if not token:
        body = req.get_json(silent=True) or {}
        token = str(body.get("passcode") or "").strip()
    return token == ADMIN_PASSCODE


@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    body = request.get_json(silent=True) or {}
    passcode = str(body.get("passcode") or "").strip()
    if passcode == ADMIN_PASSCODE:
        return jsonify({"ok": True, "token": passcode})
    return jsonify({"ok": False, "error": "Invalid passcode."}), 401


@app.route("/api/admin/data", methods=["GET"])
def admin_get_data():
    if not _authorized(request):
        return jsonify({"ok": False, "error": "Unauthorized."}), 401
    return jsonify({"ok": True, "data": load_data()})


@app.route("/api/admin/save", methods=["POST"])
def admin_save_data():
    if not _authorized(request):
        return jsonify({"ok": False, "error": "Unauthorized."}), 401

    body = request.get_json(silent=True) or {}
    new_data = body.get("data")
    if not isinstance(new_data, dict):
        return jsonify({"ok": False, "error": "Invalid portfolio payload."}), 400

    current = load_data()
    current["profile"] = new_data.get("profile", current["profile"])
    current["certifications"] = new_data.get("certifications", current["certifications"])
    current["experience"] = new_data.get("experience", current["experience"])
    if "messages" in new_data and isinstance(new_data["messages"], list):
        current["messages"] = new_data["messages"]

    save_data(current)
    return jsonify({"ok": True, "data": current})


if __name__ == "__main__":
    load_data()
    app.run(host="127.0.0.1", port=5000, debug=True)