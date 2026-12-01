import collections
import json
import sys


DEFAULTS = {
    "model": "momentum",
    "fast": 16,
    "slow": 48,
    "entry_bps": 12,
    "exit_bps": 20,
    "stop_bps": 160,
    "core_bps": 8000,
    "clip_bps": 1500,
    "pace": 9,
    "activity_trades": 22,
}


class TrendScalper:
    def __init__(self, hello, settings=None):
        self.settings = dict(DEFAULTS)
        if settings is not None:
            self.settings.update(settings)
        self.symbol = hello["symbols"][0]["symbol"]
        metadata = hello["symbols"][0]
        self.value_divisor = 10 ** (
            metadata["price_scale"]
            + metadata["qty_scale"]
            - hello["capital"]["quote_scale"]
        )
        self.minimum = int(hello["fees"]["min_notional_quote_units"])
        self.fee_bps = hello["fees"]["fee_bps"]
        self.slippage_bps = hello["fees"]["slippage_bps"]
        self.closes = collections.deque(maxlen=self.settings["slow"])
        self.fast_average = None
        self.slow_average = None
        self.previous_slow = None
        self.bullish = False
        self.high_water = 0
        self.observed = 0
        self.filled_trades = 0

    def update_signal(self, close):
        prior_high = max(self.closes) if self.closes else close
        self.closes.append(close)
        self.previous_slow = self.slow_average
        if self.fast_average is None:
            self.fast_average = close
            self.slow_average = close
        else:
            self.fast_average += 2 * (close - self.fast_average) / (
                self.settings["fast"] + 1
            )
            self.slow_average += 2 * (close - self.slow_average) / (
                self.settings["slow"] + 1
            )
        self.observed += 1
        self.high_water = max(self.high_water, close) if self.bullish else close
        if self.observed < self.settings["fast"]:
            return
        spread = 10000 * (self.fast_average / self.slow_average - 1)
        deviation = 10000 * (close / self.slow_average - 1)
        retreat = 10000 * (close / self.high_water - 1)
        model = self.settings["model"]
        if model == "reversion":
            enter = deviation < -self.settings["entry_bps"]
            leave = deviation > self.settings["exit_bps"]
        elif model == "breakout":
            enter = close * 10000 > prior_high * (
                10000 + self.settings["entry_bps"]
            )
            leave = spread < -self.settings["exit_bps"]
        else:
            enter = spread > self.settings["entry_bps"]
            leave = spread < -self.settings["exit_bps"]
        if self.bullish and (leave or retreat < -self.settings["stop_bps"]):
            self.bullish = False
        elif not self.bullish and enter:
            self.bullish = True
            self.high_water = close

    def orders(self, batch):
        self.filled_trades += sum(
            fill["status"] == "filled" and not fill["client_id"].startswith("_")
            for fill in batch.get("fills", [])
        )
        bar = next(
            (item for item in batch["bars"] if item["symbol"] == self.symbol),
            None,
        )
        if bar is None:
            return []
        close = int(bar["c"])
        self.update_signal(close)
        if self.observed < self.settings["fast"]:
            return []
        account = batch["account"]
        cash = int(account["cash_quote_units"])
        quantity = sum(
            int(position["qty"])
            for position in account["positions"]
            if position["symbol"] == self.symbol
        )
        position_value = quantity * close // self.value_divisor
        equity = cash + position_value
        weight = self.settings["core_bps"] if self.bullish else 0
        if self.filled_trades < self.settings["activity_trades"] and (
            self.observed // self.settings["pace"]
        ) % 2:
            weight += self.settings["clip_bps"]
        weight = min(10000, weight)
        target = equity * weight // 10000
        difference = target - position_value
        base = {
            "client_id": "trade-" + str(batch["seq"]),
            "symbol": self.symbol,
            "max_slippage_bps": 200,
        }
        if difference >= self.minimum:
            spend = min(cash, difference)
            if spend >= self.minimum:
                return [dict(base, side="buy", notional_quote_units=str(spend))]
        elif difference <= -self.minimum or (weight == 0 and quantity):
            sell_quantity = (
                quantity
                if weight == 0
                else min(quantity, (-difference * self.value_divisor + close - 1) // close)
            )
            if sell_quantity:
                return [dict(base, side="sell", qty=str(sell_quantity))]
        return []


def main():
    strategy = None
    for line in sys.stdin:
        message = json.loads(line)
        if message["type"] == "hello":
            strategy = TrendScalper(message)
        elif message["type"] == "batch":
            reply = {
                "type": "reply",
                "seq": message["seq"],
                "orders": strategy.orders(message),
            }
            sys.stdout.write(json.dumps(reply, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        elif message["type"] == "done":
            return


if __name__ == "__main__":
    main()
