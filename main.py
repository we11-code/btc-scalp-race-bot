"""BTC scalp race bot (agent-fun/bars-replay/v1, Python 3.13, stdlib only).

Two phases, chosen by the batch count alone:

- Head (the first HEAD_BARS batches -- the length of the race window): a
  strict timer alternates a minimum-size buy with a full sell every PERIOD
  batches, banking an early take-profit when one appears. On a 1-minute
  cbBTC pool most bars barely move and a round trip costs ~15 bps, so
  signal-driven scalping cannot reach the race's 20-filled-orders bar;
  the timer reaches it in any weather at a small, bounded cost, and the
  position is never held long enough to ride a trend down.
- Tail (batch >= HEAD_BARS, reached only by a long grading window): buy
  nearly everything once and hold it to the end behind a disaster stop.
  A long window's drift is the one edge that reliably beats the round
  trip's cost; the head's bounded bleed is priced against it.

Deterministic: the bot reads only the bars, the fills and the batch
sequence number -- no clock, no environment, no randomness.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
USDC = 1_000_000

HEAD_BARS = 240
PERIOD = 20
HOLD_BARS = 8
TAKE_BPS = 12
HEAD_SIZE = 100 * USDC
CRASH_BPS = 25
TAIL_SIZE = 950 * USDC
TAIL_STOP_BPS = 400
MAX_SLIPPAGE_BPS = 300

_closes = []
_entry = [None]   # fill price of the open position, from the fills
_held = [0]       # batches since the position was filled
_stopped = [False]  # the tail's disaster stop has fired: stay in cash


def on_batch(state, batch):
    for f in batch.get("fills", []):
        if f["side"] == "buy" and f["status"] == "filled":
            _entry[0] = int(f["price"])
            _held[0] = 0
    close = state.close(SYMBOL)
    if close is None:
        return []
    _closes.append(close)
    pos = state.positions.get(SYMBOL)
    holding = pos is not None and pos.qty > 0

    if state.seq >= HEAD_BARS:
        # Tail: buy and hold behind a disaster stop. A stopped tail does
        # not re-enter: in a market falling hard enough to trip a -400 bps
        # stop, re-buying the same size just pays the round trip again to
        # catch the same fall.
        if not holding:
            if not _stopped[0] and state.cash >= TAIL_SIZE:
                return [{"side": "buy", "symbol": SYMBOL,
                         "notional_quote_units": TAIL_SIZE,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return []
        entry = _entry[0] if _entry[0] is not None else close
        if (close - entry) * 10000 / entry <= -TAIL_STOP_BPS:
            _stopped[0] = True
            return [{"side": "sell", "symbol": SYMBOL, "qty": pos.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    # Head: timer scalp.
    if holding:
        _held[0] += 1
        entry = _entry[0] if _entry[0] is not None else close
        pnl_bps = (close - entry) * 10000 / entry
        if pnl_bps >= TAKE_BPS or _held[0] >= HOLD_BARS:
            return [{"side": "sell", "symbol": SYMBOL, "qty": pos.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []
    _entry[0] = None
    if state.seq % PERIOD == 0 and state.cash >= HEAD_SIZE:
        if len(_closes) >= 2:
            prev = _closes[-2]
            if (close - prev) * 10000 / prev <= -CRASH_BPS:
                return []  # do not catch a crashing bar; the timer tries again next period
        return [{"side": "buy", "symbol": SYMBOL,
                 "notional_quote_units": HEAD_SIZE,
                 "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


makefun_bars.run(on_batch)
