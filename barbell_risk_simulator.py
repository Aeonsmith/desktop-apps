#!/usr/bin/env python3
"""
Barbell Strategy (80/20) Risk Management & Monte Carlo Backtester
Simulates a classic Nassim Taleb Barbell Portfolio:
 - 80% in ultra-safe, liquid yield (HYSA / T-Bills @ ~4.5% APY)
 - 20% in high-asymmetry risk assets (crypto, high-volatility equities, seed bets)
With dynamic rebalancing, trailing stop-losses, and drawdown analysis.
"""

import argparse
import math
import random
import statistics


class BarbellSimulator:
    def __init__(
        self,
        initial_capital: float = 100000.0,
        safe_alloc_ratio: float = 0.80,
        safe_annual_apy: float = 0.045,
        risk_expected_annual_ret: float = 0.35,
        risk_annual_volatility: float = 0.80,
        stop_loss_pct: float = 0.25,
        rebalance_months: int = 6,
    ):
        self.initial_capital = initial_capital
        self.safe_ratio = safe_alloc_ratio
        self.risk_ratio = 1.0 - safe_alloc_ratio
        self.safe_apy = safe_annual_apy
        self.risk_ret = risk_expected_annual_ret
        self.risk_vol = risk_annual_volatility
        self.stop_loss = stop_loss_pct
        self.rebalance_interval = rebalance_months

    def run_single_simulation(self, years: int = 5, monthly_steps: int = 12) -> dict:
        """Simulates one multi-year portfolio path with monthly compounding & rebalancing."""
        total_months = years * monthly_steps
        monthly_safe_yield = (1.0 + self.safe_apy) ** (1.0 / 12.0) - 1.0
        monthly_risk_mu = self.risk_ret / 12.0
        monthly_risk_sigma = self.risk_vol / math.sqrt(12.0)

        # Allocate capital
        safe_bucket = self.initial_capital * self.safe_ratio
        risk_bucket = self.initial_capital * self.risk_ratio

        portfolio_history = [self.initial_capital]
        drawdowns = [0.0]
        peak_value = self.initial_capital
        risk_peak = risk_bucket

        for month in range(1, total_months + 1):
            # 1. Safe Bucket: Guaranteed liquid compound yield
            safe_bucket *= (1.0 + monthly_safe_yield)

            # 2. Risk Bucket: Geometric Brownian Motion with Fat-Tail Black Swan jumps
            z = random.gauss(0, 1)
            # 2% probability of asymmetric black swan spike (+120%) or crash (-50%)
            jump = 0.0
            if random.random() < 0.02:
                jump = random.choice([1.20, -0.50])

            monthly_change = (monthly_risk_mu - 0.5 * (monthly_risk_sigma ** 2)) + (monthly_risk_sigma * z) + jump
            risk_bucket *= math.exp(monthly_change)

            # 3. Trailing Stop-Loss Protection on Risk Bucket
            if risk_bucket > risk_peak:
                risk_peak = risk_bucket
            elif (risk_peak - risk_bucket) / risk_peak >= self.stop_loss:
                # Trigger stop-loss: lock in remaining risk capital into safe bucket until next rebalance
                safe_bucket += risk_bucket
                risk_bucket = 0.0

            # 4. Periodic Rebalancing (Harvesting asymmetric gains back to safe bucket)
            if month % self.rebalance_interval == 0:
                current_total = safe_bucket + risk_bucket
                safe_bucket = current_total * self.safe_ratio
                risk_bucket = current_total * self.risk_ratio
                risk_peak = risk_bucket

            total_val = safe_bucket + risk_bucket
            portfolio_history.append(total_val)

            if total_val > peak_value:
                peak_value = total_val
            dd = (peak_value - total_val) / peak_value
            drawdowns.append(dd)

        # Calculate annual returns
        total_return = (portfolio_history[-1] - self.initial_capital) / self.initial_capital
        cagr = ((portfolio_history[-1] / self.initial_capital) ** (1.0 / years)) - 1.0

        return {
            "final_value": portfolio_history[-1],
            "total_return": total_return,
            "cagr": cagr,
            "max_drawdown": max(drawdowns),
            "history": portfolio_history,
        }

    def run_monte_carlo(self, num_trials: int = 1000, years: int = 5) -> dict:
        """Executes Monte Carlo trials across thousands of market scenarios."""
        results = [self.run_single_simulation(years=years) for _ in range(num_trials)]

        final_values = [r["final_value"] for r in results]
        cagrs = [r["cagr"] for r in results]
        drawdowns = [r["max_drawdown"] for r in results]

        final_values.sort()
        capital_preserved_count = sum(1 for v in final_values if v >= self.initial_capital)

        return {
            "trials": num_trials,
            "years": years,
            "mean_final": statistics.mean(final_values),
            "median_final": statistics.median(final_values),
            "p10_final": final_values[int(0.10 * num_trials)],
            "p90_final": final_values[int(0.90 * num_trials)],
            "mean_cagr": statistics.mean(cagrs),
            "median_cagr": statistics.median(cagrs),
            "mean_max_dd": statistics.mean(drawdowns),
            "worst_max_dd": max(drawdowns),
            "capital_preservation_rate": (capital_preserved_count / num_trials) * 100.0,
        }


def print_backtest_report(metrics: dict, initial_cap: float):
    report = f"""
==============================================================================
   🛡️ 80/20 BARBELL PORTFOLIO MONTE CARLO BACKTEST RESULTS ({metrics['years']} YEARS)
==============================================================================
 • Initial Capital           : ${initial_cap:,.2f}
 • Monte Carlo Trials        : {metrics['trials']:,} simulated market paths
 • Safe Asset (80% Buffer)   : HYSA / T-Bills (4.5% APY Risk-Free Yield)
 • Risk Asset (20% Rocket)   : High-Volatility Asymmetric Growth (80% Vol)
 • Rebalance Frequency       : Semi-Annual (Every 6 Months)
 • Stop-Loss Threshold       : 25% Trailing Drawdown Cutoff
------------------------------------------------------------------------------
 📊 PORTFOLIO PERFORMANCE METRICS:
------------------------------------------------------------------------------
 • Median Final Portfolio    : ${metrics['median_final']:,.2f} ({((metrics['median_final'] - initial_cap) / initial_cap) * 100:+.1f}%)
 • Mean Final Portfolio      : ${metrics['mean_final']:,.2f} ({((metrics['mean_final'] - initial_cap) / initial_cap) * 100:+.1f}%)
 • Top 10% Outcome (90th %)  : ${metrics['p90_final']:,.2f}
 • Bottom 10% Outcome (10th%): ${metrics['p10_final']:,.2f}
 • Compound Annual Growth Rate: {metrics['median_cagr'] * 100:.2f}% Median CAGR ({metrics['mean_cagr'] * 100:.2f}% Mean)
------------------------------------------------------------------------------
 🛡️ DOWNSIDE & RISK CONTROL METRICS:
------------------------------------------------------------------------------
 • Average Max Drawdown      : {metrics['mean_max_dd'] * 100:.2f}%
 • Worst-Case Max Drawdown   : {metrics['worst_max_dd'] * 100:.2f}%
 • Capital Preservation Rate : {metrics['capital_preservation_rate']:.1f}% (Chance of ending >= initial capital)
==============================================================================
"""
    print(report)


def main():
    parser = argparse.ArgumentParser(description="Barbell 80/20 Strategy Risk Simulator & Backtester")
    parser.add_argument("--capital", type=float, default=100000.0, help="Initial capital in dollars")
    parser.add_argument("--trials", type=int, default=1000, help="Number of Monte Carlo trials")
    parser.add_argument("--years", type=int, default=5, help="Simulation duration in years")
    parser.add_argument("--safe-ratio", type=float, default=0.80, help="Safe bucket fraction (default: 0.80)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")

    args = parser.parse_args()

    random.seed(args.seed)

    sim = BarbellSimulator(
        initial_capital=args.capital,
        safe_alloc_ratio=args.safe_ratio,
        safe_annual_apy=0.045,
        risk_expected_annual_ret=0.35,
        risk_annual_volatility=0.80,
        stop_loss_pct=0.25,
        rebalance_months=6,
    )

    metrics = sim.run_monte_carlo(num_trials=args.trials, years=args.years)
    print_backtest_report(metrics, args.capital)


if __name__ == "__main__":
    main()
