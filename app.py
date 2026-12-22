"""Lab 06 web server: FET Bias & Q-Point Analyzer (Flask).

Run:  python app.py            -> http://127.0.0.1:8000
All engineering calculations are done by fet_solver.py (single source).
"""

import argparse
import json

from flask import Flask, jsonify, render_template, request

from fet_solver import PRESETS, solve_fet

app = Flask(__name__)


@app.get("/")
def index():
    presets = {
        code: {"device": device, "bias": bias, "params": params}
        for code, (device, bias, params) in PRESETS.items()
    }
    return render_template("index.html", presets_json=json.dumps(presets))


@app.post("/api/solve")
def api_solve():
    data = request.get_json(silent=True) or {}
    device = data.get("device")
    bias = data.get("bias")
    params = data.get("params") or {}
    if not device or not bias:
        return jsonify({"error": "device and bias are required"}), 400
    try:
        result = solve_fet(device, bias, params)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FET Bias & Q-Point Analyzer (Lab 06)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, debug=False)
