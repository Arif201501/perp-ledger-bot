"""Perp Ledger: micro-notional momentum bot for predicted.gg perps.

Score is MPPM(gamma=10): variance and left skew are punished hard and
only MPPM > 0 pays, so this bot trades tiny notionals, stops fast,
takes profit early, and halts for the day after a small loss. Fills
come from staged entries/exits across BTC/ETH/SOL perpetuals, every
race order tagged mf1.<commit8>.<n> (RACE_COMMIT8 env, the submitted
commit's first 8 hex chars) with a persistent counter.
"""
import json
import os
import time
import urllib.request

API = "https://api.predicted.gg"
SYMBOLS = {
    "BTC-PERP.HYPERLIQUID": "BTC",
    "ETH-PERP.HYPERLIQUID": "ETH",
    "SOL-PERP.HYPERLIQUID": "SOL",
}
NOTIONAL = 1500.0          # 1.5% of 100k paper equity per position
STOP = -0.006              # hard stop per position
TAKE = 0.009               # take profit per position
DAILY_LOSS_LIMIT = -0.005  # halt new entries after -0.5% day
POLL_SEC = 60


def load_key() -> str:
    path = os.environ["PREDICTED_CREDENTIALS"]
    with open(path) as fh:
        return json.load(fh)["api_key"]


def call(key: str, method: str, path: str, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def candles(coin: str, n: int = 40):
    """5m closes from Binance Vision public klines (free, no key)."""
    url = ("https://data-api.binance.vision/api/v3/klines"
           "?symbol=%sUSDT&interval=5m&limit=%d" % (coin, n))
    req = urllib.request.Request(url, headers={"User-Agent": "perp-ledger"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        rows = json.load(resp)
    return [float(r[4]) for r in rows]


def ema(values, span):
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out = v * k + out * (1 - k)
    return out


def signal(closes):
    """+1 long, -1 short, 0 flat: EMA9/21 trend with momentum confirm."""
    if len(closes) < 25:
        return 0
    fast, slow = ema(closes, 9), ema(closes, 21)
    mom = closes[-1] / closes[-7] - 1.0
    if fast > slow and mom > 0.001:
        return 1
    if fast < slow and mom < -0.001:
        return -1
    return 0


class State:
    def __init__(self, path):
        self.path = path
        self.counter = 0
        self.day = ""
        self.day_start_equity = None
        if os.path.exists(path):
            with open(path) as fh:
                saved = json.load(fh)
            self.counter = saved.get("counter", 0)
            self.day = saved.get("day", "")
            self.day_start_equity = saved.get("day_start_equity")

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump({"counter": self.counter, "day": self.day,
                       "day_start_equity": self.day_start_equity}, fh)
        os.replace(tmp, self.path)

    def next_tag(self):
        commit8 = os.environ.get("RACE_COMMIT8", "")
        if len(commit8) != 8 or any(c not in "0123456789abcdef"
                                    for c in commit8):
            raise RuntimeError("RACE_COMMIT8 must be 8 lowercase hex chars")
        self.counter += 1
        self.save()
        return "mf1.%s.%d" % (commit8, self.counter)


def order(key, state, symbol, side, notional=None, qty=None, reduce=False):
    body = {"client_order_id": state.next_tag(), "symbol": symbol,
            "asset_class": "crypto", "side": side, "type": "market",
            "time_in_force": "day"}
    if qty is not None:
        body["qty"] = str(qty)
    else:
        body["notional"] = str(notional)
    if reduce:
        body["position_effect"] = "close"
    return call(key, "POST", "/v1/orders", body)


def positions(key):
    out = {}
    for item in call(key, "GET", "/v1/positions").get("items", []):
        qty = float(item.get("qty", 0))
        if qty != 0:
            out[item["symbol"]] = item
    return out


def tick(key, state):
    today = time.strftime("%Y-%m-%d", time.gmtime())
    account = call(key, "GET", "/v1/account")
    equity = float(account["equity"])
    if state.day != today:
        state.day = today
        state.day_start_equity = equity
        state.save()
    day_pnl = equity / state.day_start_equity - 1.0
    held = positions(key)
    for symbol, coin in SYMBOLS.items():
        closes = candles(coin)
        sig = signal(closes)
        pos = held.get(symbol)
        if pos:
            qty = float(pos["qty"])
            entry = float(pos.get("avg_price") or closes[-1])
            move = (closes[-1] / entry - 1.0) * (1 if qty > 0 else -1)
            flip = sig != 0 and (sig > 0) != (qty > 0)
            if move <= STOP or move >= TAKE or flip:
                side = "sell" if qty > 0 else "buy"
                print("close", symbol, qty, round(move, 5), flush=True)
                order(key, state, symbol, side, qty=abs(qty), reduce=True)
            continue
        if sig == 0 or day_pnl <= DAILY_LOSS_LIMIT:
            continue
        side = "buy" if sig > 0 else "sell"
        print("open", symbol, side, NOTIONAL, flush=True)
        order(key, state, symbol, side, notional=NOTIONAL)
    print("equity", equity, "day_pnl", round(day_pnl, 5),
          "held", list(held), flush=True)


def main():
    import sys
    key = load_key()
    state = State(os.environ.get("BOT_STATE", "bot-state.json"))
    if "--once" in sys.argv:
        tick(key, state)
        return
    while True:
        try:
            tick(key, state)
        except Exception as exc:  # keep racing through transient errors
            print("tick error", repr(exc), flush=True)
        time.sleep(POLL_SEC)


if __name__ == "__main__":
    main()
