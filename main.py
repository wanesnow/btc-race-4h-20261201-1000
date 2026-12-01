import collections
import json
import sys


DEFAULTS = {
    "model": "momentum",
    "fast": 8,
    "slow": 64,
    "entry_bps": 40,
    "exit_bps": 40,
    "stop_bps": 160,
    "core_bps": 8000,
    "clip_bps": 1100,
    "pace": 6,
    "activity_trades": 22,
    "risk_bps": 1500,
    "liquidity_divisor": 500,
    "cooldown": 8,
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
        self.highest_equity = 0
        self.defensive = False
        self.entry_threshold = self.settings["entry_bps"]
        self.cooldown_remaining = 0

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
        if self.cooldown_remaining:
            self.cooldown_remaining -= 1
            return
        if self.observed < self.settings["fast"]:
            return
        spread = 10000 * (self.fast_average / self.slow_average - 1)
        deviation = 10000 * (close / self.slow_average - 1)
        retreat = 10000 * (close / self.high_water - 1)
        model = self.settings["model"]
        if model == "reversion":
            enter = deviation < -self.entry_threshold
            leave = deviation > self.settings["exit_bps"]
        elif model == "breakout":
            enter = close * 10000 > prior_high * (
                10000 + self.entry_threshold
            )
            leave = spread < -self.settings["exit_bps"]
        else:
            enter = spread > self.entry_threshold
            leave = spread < -self.settings["exit_bps"]
        stopped = retreat < -self.settings["stop_bps"]
        if self.bullish and (leave or stopped):
            self.bullish = False
            if stopped:
                self.cooldown_remaining = self.settings["cooldown"]
        elif not self.bullish and enter:
            self.bullish = True
            self.high_water = close

    def account_values(self, account, close):
        cash = int(account["cash_quote_units"])
        quantity = sum(
            int(position["qty"])
            for position in account["positions"]
            if position["symbol"] == self.symbol
        )
        position_value = quantity * close // self.value_divisor
        equity = cash + position_value
        self.highest_equity = max(self.highest_equity, equity)
        if equity * 10000 <= self.highest_equity * (
            10000 - self.settings["risk_bps"]
        ):
            self.defensive = True
        return cash, quantity, position_value, equity

    def liquidity_depth(self, bar):
        depths = [int(value) for value in bar["c_depth"]]
        product = 1
        for depth in depths:
            product *= depth
        complement_sum = sum(product // depth for depth in depths)
        return product // complement_sum

    def update_cost_threshold(self, equity, depth):
        core_notional = equity * self.settings["core_bps"] // 10000
        impact_bps = (2 * core_notional * 10000 + depth - 1) // depth
        turnover_bps = 2 * (self.fee_bps + self.slippage_bps) + impact_bps
        self.entry_threshold = max(self.settings["entry_bps"], turnover_bps)

    def target_value(self, equity, depth):
        capacity = min(equity, depth // self.settings["liquidity_divisor"])
        target = (
            equity * self.settings["core_bps"] // 10000
            if self.bullish and not self.defensive
            else 0
        )
        active = self.filled_trades < self.settings["activity_trades"]
        clip = min(
            capacity,
            max(self.minimum * 110 // 100, equity * self.settings["clip_bps"] // 10000),
        )
        if active:
            target = min(target, max(0, capacity - clip))
        if active and (
            self.observed // self.settings["pace"]
        ) % 2:
            target += clip
        return min(target, capacity)

    def rebalance_order(self, sequence, cash, quantity, position_value, target, close):
        base = {
            "client_id": "trade-" + str(sequence),
            "symbol": self.symbol,
            "max_slippage_bps": 200,
        }
        difference = target - position_value
        if difference >= self.minimum:
            spend = min(cash, difference)
            if spend >= self.minimum:
                return [dict(base, side="buy", notional_quote_units=str(spend))]
        elif difference <= -self.minimum or (target == 0 and quantity):
            sell_quantity = (
                quantity
                if target == 0
                else min(quantity, (-difference * self.value_divisor + close - 1) // close)
            )
            if sell_quantity:
                return [dict(base, side="sell", qty=str(sell_quantity))]
        return []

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
        cash, quantity, position_value, equity = self.account_values(
            batch["account"], close
        )
        depth = self.liquidity_depth(bar)
        self.update_cost_threshold(equity, depth)
        self.update_signal(close)
        if self.observed < self.settings["fast"]:
            return []
        target = self.target_value(equity, depth)
        return self.rebalance_order(
            batch["seq"], cash, quantity, position_value, target, close
        )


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
