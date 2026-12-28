"""Steady Drift live bot: small scheduled market buys, rule-based, no LLM.

State (order counter + last order time + orders placed) persists in
bot-state.json with atomic writes, so host restarts neither replay
client_order_ids nor burst orders: pacing is gated on persisted time,
never on process start. Race orders are tagged mf1.<commit8>.<n>;
COMMIT8 must be the submitted commit's first 8 hex chars, so do not
run --live before the repository commit is final.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
STATE_PATH = HERE / "bot-state.json"
API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg").rstrip("/")


def load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {"n": 0, "last_order_at": 0.0, "placed": 0}


def save_state(state: dict) -> None:
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    os.replace(tmp, STATE_PATH)


def api(path: str, key: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        API + path, data=data, method="POST" if data else "GET",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def pick_symbols(key: str) -> list[str]:
    symbols = CONFIG.get("symbols") or []
    if symbols:
        return symbols
    # Prediction race: pick open YES contracts from the instrument list.
    data = api("/v1/instruments?asset_class=prediction&resolution_status=open", key)
    rows = data.get("items") or data.get("instruments") or data.get("data") or []
    picked = []
    for row in rows:
        sym = row.get("symbol") or ""
        if sym and not row.get("close_only") and "_YES." in sym:
            picked.append(sym)
        if len(picked) >= CONFIG.get("max_symbols", 6):
            break
    return picked


def main() -> int:
    live = "--live" in sys.argv
    key = os.environ.get("CT_API_KEY", "")
    commit8 = os.environ.get("COMMIT8", "")
    if live and (not key or len(commit8) != 8):
        print("CT_API_KEY and COMMIT8 (8 hex) required for --live", file=sys.stderr)
        return 2
    state = load_state()
    print(f"{CONFIG['slug']} bot started live={live} state={state}", flush=True)
    while True:
        now = time.time()
        due = now - state["last_order_at"] >= CONFIG["interval_sec"]
        if due and state["placed"] < CONFIG["max_orders"]:
            symbols = pick_symbols(key) if live else (CONFIG.get("symbols") or ["<picked-at-runtime>"])
            for symbol in symbols:
                state["n"] += 1
                order = {
                    "client_order_id": f"mf1.{commit8 or 'dryrun00'}.{state['n']}",
                    "symbol": symbol,
                    "asset_class": CONFIG["asset_class"],
                    "side": "buy",
                    "type": "market",
                    "time_in_force": CONFIG["time_in_force"],
                }
                order.update(CONFIG["size"])
                if live:
                    try:
                        accepted = api("/v1/orders", key, order)
                        print(time.strftime("%FT%TZ", time.gmtime()),
                              order["client_order_id"], symbol,
                              accepted.get("order", {}).get("status"), flush=True)
                    except Exception as exc:  # keep going; next interval retries pacing
                        print(f"order refused {symbol}: {exc}", file=sys.stderr, flush=True)
                else:
                    print("dry-run", order, flush=True)
                state["placed"] += 1
                state["last_order_at"] = time.time()
                save_state(state)
            if not live:
                return 0
        if not live:
            return 0
        time.sleep(60)


if __name__ == "__main__":
    raise SystemExit(main())
