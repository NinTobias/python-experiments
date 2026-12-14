"""Autoclicker controlled over a small local HTTP API (e.g. from a Stream Deck).

Setup - create a secret token and give it to the server via the environment:

    python -c "import secrets; print(secrets.token_urlsafe(32))"
    export AUTOCLICKER_TOKEN=<the token>        # Windows: set AUTOCLICKER_TOKEN=...
    python autoclicker_api.py

Every request must send the token in the header  X-Auth-Token.  Endpoints:

    POST /start   POST /stop   POST /toggle   POST /quit
    POST /speed   body: {"cps": 50}      clicks per second, 1..500
    GET  /status

    curl -X POST -H "X-Auth-Token: $AUTOCLICKER_TOKEN" http://127.0.0.1:8765/toggle

The server only listens on 127.0.0.1.
"""
import hmac
import os
import threading
import time

from flask import Flask, abort, jsonify, request
from pynput.mouse import Button, Controller
from werkzeug.serving import make_server

# ---------------- Settings ----------------

HOST = "127.0.0.1"
PORT = 8765
API_TOKEN = os.environ.get("AUTOCLICKER_TOKEN", "")

MIN_CPS = 1
MAX_CPS = 500
INITIAL_CPS = 200

mouse = Controller()
button = Button.left

app = Flask(__name__)
shutdown_event = threading.Event()


# ---------------- Autoclicker ----------------


class ClickMouse(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.running = threading.Event()
        self.lock = threading.Lock()
        self.cps = INITIAL_CPS

    def start_clicking(self):
        self.running.set()

    def stop_clicking(self):
        self.running.clear()

    def set_speed(self, cps):
        cps = max(MIN_CPS, min(MAX_CPS, int(cps)))
        with self.lock:
            self.cps = cps
        return cps

    def get_status(self):
        with self.lock:
            cps = self.cps
        return {"running": self.running.is_set(), "cps": cps}

    def run(self):
        while not shutdown_event.is_set():
            if not self.running.wait(timeout=0.05):
                continue
            if shutdown_event.is_set() or not self.running.is_set():
                continue

            mouse.click(button)

            with self.lock:
                delay = 1.0 / self.cps

            # Wait in small steps so that "stop" reacts quickly even at low speeds.
            deadline = time.monotonic() + delay
            while self.running.is_set() and not shutdown_event.is_set():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(remaining, 0.002))


clicker = ClickMouse()


# ---------------- API security ----------------


@app.before_request
def authenticate():
    if request.method == "OPTIONS":  # the browser's preflight request carries no token
        return "", 204
    supplied = request.headers.get("X-Auth-Token", "")
    if not API_TOKEN or not hmac.compare_digest(supplied, API_TOKEN):
        abort(403)


@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "X-Auth-Token, Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


# ---------------- Commands ----------------


@app.post("/start")
def start():
    clicker.start_clicking()
    return jsonify(ok=True, **clicker.get_status())


@app.post("/stop")
def stop():
    clicker.stop_clicking()
    return jsonify(ok=True, **clicker.get_status())


@app.post("/toggle")
def toggle():
    if clicker.running.is_set():
        clicker.stop_clicking()
    else:
        clicker.start_clicking()
    return jsonify(ok=True, **clicker.get_status())


@app.post("/speed")
def speed():
    data = request.get_json(silent=True) or {}
    cps = data.get("cps")
    if not isinstance(cps, int) or isinstance(cps, bool):
        abort(400, "cps must be a whole number")
    clicker.set_speed(cps)
    return jsonify(ok=True, **clicker.get_status())


@app.get("/status")
def status():
    return jsonify(ok=True, **clicker.get_status())


@app.post("/quit")
def quit_app():
    clicker.stop_clicking()
    shutdown_event.set()
    return jsonify(ok=True, message="Shutting down")


# ---------------- Start ----------------


def main():
    if not API_TOKEN:
        raise SystemExit(
            "AUTOCLICKER_TOKEN is not set. Create one with:\n"
            '  python -c "import secrets; print(secrets.token_urlsafe(32))"\n'
            "and export it as AUTOCLICKER_TOKEN before starting."
        )

    clicker.start()
    server = make_server(HOST, PORT, app)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    print(f"Autoclicker API running on http://{HOST}:{PORT}")
    print("Control it through the API only. Press Ctrl+C to stop.")

    try:
        shutdown_event.wait()
    except KeyboardInterrupt:
        pass
    finally:
        shutdown_event.set()
        clicker.stop_clicking()
        server.shutdown()
        server_thread.join(timeout=2)
        clicker.join(timeout=2)
        server.server_close()
        print("Autoclicker stopped.")


if __name__ == "__main__":
    main()
