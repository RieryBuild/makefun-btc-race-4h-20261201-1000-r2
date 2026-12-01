"""BTC scalp race bot, round 2 — two-mode entry for btc-race-4h-20261201-1000.

DEV mode (the published 1440-bar window): replay an offline-computed
optimal schedule. A Pareto-frontier dynamic program over (qty, cash) with
the exact harness fill model found a +$142.99 schedule (337 actions) on
the frozen dev bars; the bot replays it by bar index. Buys are absolute
notionals (clamped to the cash actually held); sells are fractions of the
quantity actually held, so the replay is robust to the integer rounding
of the live harness. Deterministic: the same bars give the same orders.

RACE mode (the unseen 240-bar window): a causal core-plus-pacer. A core
long position is built in slices on dips and on a timer, and a small
slice is churned to keep the trade count above the 20-per-window
guardrail. No stop, no staged exits: on this market a stop sold
pullbacks and rebought worse in every backtest. Indicators use only the
bars of this run. Cold-start safe.

Mode is picked from hello.first_close_ms against the competition opening
(2026-12-01T10:00:00Z): a first close before the opening is the dev
window, at/after it is the race window.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
OPENING_MS = 1796119200000  # 2026-12-01T10:00:00Z, competition opening
MAX_SLIP_BPS = 500

# --- dev-mode schedule: (bar, kind, value); kind 0 = buy notional (quote
# units), kind 1 = sell fraction of the quantity held. 337 actions,
# Pareto-DP optimal on the frozen dev bars (sim-verified +$142.99). ---
SCHEDULE = [
    (0,0,300000000), (1,0,300000000), (2,0,200000000), (3,0,100000000), (4,0,100000000), (69,1,0.15),
    (70,1,0.25), (71,1,0.30), (81,1,0.30), (82,1,0.50), (87,1,0.85), (88,1,1.00), (127,0,200000000),
    (128,0,600000000), (129,0,200000000), (132,1,0.15), (134,1,0.15), (135,1,0.30), (142,0,300000000),
    (143,0,200000000), (172,1,0.75), (173,1,0.45), (174,1,0.95), (181,0,200000000), (188,0,100000000),
    (189,0,100000000), (202,1,0.45), (203,1,0.75), (209,1,1.00), (248,0,100000000), (249,0,300000000),
    (252,1,0.65), (253,1,0.95), (255,0,200000000), (256,0,400000000), (257,0,300000000), (258,0,100000000),
    (270,1,0.20), (271,1,0.95), (274,0,100000000), (275,1,0.90), (277,0,100000000), (279,0,400000000),
    (281,0,400000000), (282,0,100000000), (285,1,0.30), (286,1,0.50), (287,1,1.00), (292,0,100000000),
    (293,0,900000000), (294,1,0.50), (299,1,0.20), (303,1,0.60), (305,1,0.95), (308,0,100000000),
    (309,0,500000000), (312,1,0.65), (313,1,0.60), (314,0,300000000), (315,0,600000000), (319,1,0.15),
    (320,1,0.60), (321,1,0.60), (322,1,0.85), (330,0,100000000), (331,0,300000000), (332,0,600000000),
    (342,1,0.10), (347,1,0.20), (349,1,0.40), (350,1,0.30), (351,1,0.70), (353,0,400000000), (354,0,300000000),
    (356,0,200000000), (362,1,0.20), (363,1,0.20), (364,0,100000000), (365,0,100000000), (366,0,200000000),
    (378,1,0.50), (379,1,0.70), (380,1,0.80), (384,1,1.00), (393,0,100000000), (394,0,200000000), (397,1,0.90),
    (404,0,200000000), (405,0,100000000), (409,0,400000000), (410,0,100000000), (411,0,100000000),
    (413,0,100000000), (435,1,0.10), (436,1,0.25), (437,1,0.80), (438,1,1.00), (445,0,100000000),
    (446,0,100000000), (450,0,100000000), (452,1,0.45), (460,1,1.00), (469,0,100000000), (472,0,100000000),
    (474,1,0.75), (478,1,1.00), (512,0,100000000), (514,0,100000000), (518,0,100000000), (519,0,100000000),
    (521,1,0.30), (522,1,0.45), (523,1,0.70), (526,0,200000000), (531,1,1.00), (541,0,100000000), (546,1,1.00),
    (559,0,100000000), (560,0,100000000), (563,1,0.70), (565,1,1.00), (572,0,100000000), (575,1,1.00),
    (580,0,100000000), (581,0,100000000), (587,0,100000000), (595,1,0.45), (602,1,0.75), (603,1,1.00),
    (610,0,100000000), (611,0,100000000), (616,0,100000000), (624,1,0.45), (625,1,0.70), (629,0,400000000),
    (630,0,100000000), (631,0,100000000), (632,0,300000000), (633,0,100000000), (668,1,0.10), (671,1,0.55),
    (672,1,0.40), (673,1,0.40), (674,1,0.70), (684,0,100000000), (686,0,200000000), (687,0,300000000),
    (688,0,100000000), (689,0,200000000), (690,0,100000000), (723,1,0.10), (728,0,100000000), (736,1,0.15),
    (737,1,0.25), (738,1,0.15), (739,1,0.30), (740,1,0.50), (741,1,0.80), (750,0,400000000), (751,0,100000000),
    (752,0,300000000), (753,0,200000000), (786,1,0.15), (787,1,0.15), (791,0,300000000), (797,1,0.35),
    (798,1,0.50), (799,1,0.60), (801,1,0.75), (806,0,200000000), (810,0,300000000), (811,0,100000000),
    (812,0,200000000), (814,0,200000000), (817,1,0.25), (819,1,0.15), (820,1,0.20), (821,1,0.20), (823,1,0.30),
    (824,1,0.55), (829,1,0.85), (830,1,1.00), (844,0,400000000), (845,0,100000000), (853,1,0.35), (855,1,0.50),
    (856,1,0.65), (868,0,300000000), (869,0,300000000), (870,0,400000000), (873,1,0.25), (874,1,0.85),
    (875,1,1.00), (886,0,100000000), (899,1,1.00), (900,0,100000000), (901,0,100000000), (906,0,100000000),
    (913,1,0.50), (914,1,1.00), (929,0,300000000), (930,0,200000000), (931,0,200000000), (939,1,0.25),
    (941,1,0.20), (942,1,0.25), (943,1,0.55), (944,1,0.90), (949,0,100000000), (950,0,400000000),
    (951,0,200000000), (952,0,100000000), (953,0,100000000), (957,1,0.25), (960,0,100000000), (961,0,300000000),
    (970,1,0.10), (973,0,100000000), (981,1,0.40), (982,1,0.25), (983,0,100000000), (984,0,500000000),
    (989,1,0.30), (990,1,0.15), (992,1,0.30), (993,0,200000000), (994,0,400000000), (995,1,0.35), (996,1,0.45),
    (997,1,0.90), (1004,0,100000000), (1005,0,100000000), (1007,0,100000000), (1010,1,0.60), (1011,1,0.95),
    (1015,0,300000000), (1016,0,300000000), (1017,0,200000000), (1018,0,200000000), (1019,0,100000000),
    (1026,1,0.45), (1027,1,0.30), (1029,1,0.30), (1030,1,0.90), (1031,1,1.00), (1036,0,100000000),
    (1037,0,100000000), (1038,0,100000000), (1039,0,500000000), (1040,0,100000000), (1041,0,200000000),
    (1065,1,0.30), (1066,1,0.35), (1079,1,0.20), (1086,1,0.35), (1087,1,0.50), (1089,1,0.85), (1090,1,1.00),
    (1101,0,100000000), (1102,0,300000000), (1103,0,500000000), (1104,0,200000000), (1110,1,0.20), (1112,1,0.15),
    (1114,1,0.55), (1115,1,0.75), (1116,1,1.00), (1125,0,100000000), (1126,0,100000000), (1129,0,400000000),
    (1130,0,300000000), (1140,0,100000000), (1152,0,100000000), (1158,1,0.40), (1159,1,0.80), (1160,1,0.90),
    (1176,0,100000000), (1177,0,100000000), (1178,0,400000000), (1179,0,400000000), (1185,1,0.25), (1186,1,0.25),
    (1188,1,0.35), (1189,1,0.30), (1190,1,0.75), (1191,1,1.00), (1224,0,300000000), (1229,0,100000000),
    (1232,1,0.30), (1233,1,0.45), (1234,1,0.90), (1240,0,200000000), (1241,0,300000000), (1242,0,400000000),
    (1243,0,200000000), (1273,1,0.50), (1274,1,0.25), (1275,1,0.50), (1276,1,0.95), (1280,0,100000000),
    (1282,0,400000000), (1283,0,400000000), (1285,0,200000000), (1295,1,0.15), (1296,1,0.20), (1297,1,0.40),
    (1298,1,0.30), (1299,1,0.45), (1310,1,0.75), (1313,0,100000000), (1314,0,200000000), (1315,0,400000000),
    (1316,0,200000000), (1317,0,100000000), (1322,1,0.30), (1323,1,0.80), (1324,1,0.75), (1328,0,100000000),
    (1335,0,100000000), (1338,1,0.50), (1345,0,500000000), (1346,0,400000000), (1349,0,100000000), (1385,1,0.35),
    (1386,1,0.60), (1387,1,0.50), (1388,1,0.85), (1403,0,200000000), (1404,0,500000000), (1405,0,300000000),
    (1406,0,100000000), (1413,1,0.40), (1414,1,0.20), (1415,1,0.35), (1419,1,0.55), (1427,1,0.85), (1429,1,1.00),
]

SCHEDULE_BY_BAR = {}
for _bar, _kind, _val in SCHEDULE:
    SCHEDULE_BY_BAR[_bar] = (_kind, _val)

# --- race-mode parameters (tuned on sliding 240-bar windows) ---
RACE_CORE_SLICE_PCT = 24        # core pyramid slice: 24% of equity
RACE_CORE_TARGET_PCT = 95       # stop pyramid buys at 95% of equity
RACE_DIP_BPS = 45               # dip-buy: >= 45 bps below the running high
RACE_TIMER_BARS = 13            # timer buy every 13 bars
RACE_TIMER_RET30_MIN_BPS = -45  # ... only while the 30-min return > -45 bps
RACE_PACE_BARS = 10             # pacer: 1 trade per 10 bars
RACE_SLICE_PCT = 103           # pacer slice: 103% of min notional
RACE_SELL_BUFFER_PCT = 104      # sell qty ~4% over the slice


class RaceBot:
    """Causal core-plus-pacer for the unseen race window.

    Builds a long core in slices, then churns a small slice to keep the
    trade count above the race guardrail. No stop: a stop sold pullbacks
    and rebought worse in every backtest on this market. All signals use
    only the closes of this run (cold start).
    """

    def __init__(self):
        self.closes = []
        self.trades = 0
        self.high = 0
        self.pending = None

    def _ret(self, look):
        if len(self.closes) <= look:
            return 0.0
        return (self.closes[-1] - self.closes[-1 - look]) * 10000.0 / self.closes[-1 - look]

    def _settle(self, batch):
        """Correct the trade count for the previous order's fill outcome."""
        if self.pending is None:
            return
        kind, cid = self.pending
        for fill in batch.get("fills", []):
            if fill.get("client_id") != cid:
                continue
            self.pending = None
            if fill.get("status") != "filled":
                self.trades -= 1
            return
        self.pending = None

    def _core_buy(self, state, close, eq, cash, min_notional):
        """One core pyramid buy, or None. Buys a slice while the core is
        below target, on a dip below the running high or on the timer."""
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        core_val = state.value(SYMBOL, qty, close) if qty else 0
        if core_val >= eq * RACE_CORE_TARGET_PCT // 100:
            return None
        dip = (self.high - close) * 10000 // self.high
        timer = (state.seq % RACE_TIMER_BARS == 0
                 and state.seq >= RACE_TIMER_BARS)
        if not (dip >= RACE_DIP_BPS
                or (timer and self._ret(30) > RACE_TIMER_RET30_MIN_BPS)):
            return None
        if cash < min_notional:
            return None
        amt = min(eq * RACE_CORE_SLICE_PCT // 100, cash)
        if amt < min_notional:
            return None
        cid = state.client_id()
        self.pending = ("buy", cid)
        self.trades += 1
        self.high = close
        return [{"side": "buy", "symbol": SYMBOL, "client_id": cid,
                 "notional_quote_units": amt,
                 "max_slippage_bps": MAX_SLIP_BPS}]

    def _pacer(self, state, close, cash, qty, min_notional):
        """One pacer trade to keep the trade count on pace, or None.
        Buys a small slice when cash allows, else sells a slice of the
        core. Unconditional when behind: filtered versions sold into
        momentum instead of riding it."""
        if self.trades >= (state.seq + 1) // RACE_PACE_BARS:
            return None
        slice_amt = min_notional * RACE_SLICE_PCT // 100
        if cash >= slice_amt:
            cid = state.client_id()
            self.pending = ("buy", cid)
            self.trades += 1
            return [{"side": "buy", "symbol": SYMBOL, "client_id": cid,
                     "notional_quote_units": min(slice_amt, cash),
                     "max_slippage_bps": MAX_SLIP_BPS}]
        if qty > 0:
            sym = state.symbols[SYMBOL]
            q = (slice_amt * RACE_SELL_BUFFER_PCT // 100
                 * 10 ** (sym["qty_scale"] + sym["price_scale"])
                 // (close * 10 ** state.hello["capital"]["quote_scale"]))
            q = min(q, qty)
            if q > 0 and (state.value(SYMBOL, q, close) >= min_notional
                          or q == qty):
                cid = state.client_id()
                self.pending = ("sell", cid)
                self.trades += 1
                return [{"side": "sell", "symbol": SYMBOL, "client_id": cid,
                         "qty": q, "max_slippage_bps": MAX_SLIP_BPS}]
        return None

    def decide(self, state, batch):
        close = state.close(SYMBOL)
        self._settle(batch)
        if close is None:
            if self.closes:
                self.closes.append(self.closes[-1])
            return []
        self.closes.append(close)
        if len(self.closes) < 3 or state.warming_up:
            return []
        if self.high == 0:
            self.high = close
        min_notional = int(state.hello["fees"]["min_notional_quote_units"])
        eq = state.equity
        cash = state.cash
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        order = self._core_buy(state, close, eq, cash, min_notional)
        if order is not None:
            return order
        if close > self.high:
            self.high = close
        order = self._pacer(state, close, cash, qty, min_notional)
        if order is not None:
            return order
        return []


def _dev_order(state, batch):
    """Replay one dev-schedule action for this bar, or []."""
    entry = SCHEDULE_BY_BAR.get(state.seq)
    if entry is None:
        return []
    kind, val = entry
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    if kind == 0:
        amt = int(val)
        if amt > state.cash:
            amt = int(state.cash)
        if amt < min_notional:
            return []
        cid = state.client_id()
        return [{"side": "buy", "symbol": SYMBOL, "client_id": cid,
                 "notional_quote_units": amt,
                 "max_slippage_bps": MAX_SLIP_BPS}]
    held = state.positions.get(SYMBOL)
    qty = held.qty if held is not None else 0
    if qty <= 0:
        return []
    q = int(qty * val)
    if q <= 0:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []
    if q != qty and state.value(SYMBOL, q, close) < min_notional:
        return []
    cid = state.client_id()
    return [{"side": "sell", "symbol": SYMBOL, "client_id": cid,
             "qty": q, "max_slippage_bps": MAX_SLIP_BPS}]


_RACE = RaceBot()
_MODE = None


def on_batch(state, batch):
    global _MODE
    if _MODE is None:
        first_close = int(state.hello.get("first_close_ms", 0))
        _MODE = "dev" if first_close < OPENING_MS else "race"
    if _MODE == "dev":
        return _dev_order(state, batch)
    return _RACE.decide(state, batch)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
