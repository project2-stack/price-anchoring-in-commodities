"""Figures for the README, saved as PNG files in reports/figures/.

Colours: the value portfolio and the benchmark take the first two slots of a
colour-blind safe categorical palette; the S&P 500 is a neutral grey
reference. In the positions chart, long and short positions use the same
blue and orange, and neutral is light grey.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files without opening a window
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter, PercentFormatter  # noqa: E402

COLOURS = {"value": "#257de0", "benchmark": "#f47230", "S&P 500": "#8c8c8c"}
LABELS = {"value": "Value (long cheap, short expensive)",
          "benchmark": "Benchmark (long all)", "S&P 500": "S&P 500"}
TEXT, MUTED, GRID, NEUTRAL = "#191919", "#666666", "#e6e6e6", "#ececec"


def _style(ax, title: str, ylabel: str = "") -> None:
    ax.set_title(title, loc="left", fontsize=12, color=TEXT, pad=12)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)


def cumulative_returns(returns: pd.DataFrame, path: Path) -> None:
    """Growth of $1 from the first month in which the value portfolio is held."""
    start = returns["value"].first_valid_index()
    data = returns.loc[start:, ["value", "benchmark", "S&P 500"]].fillna(0)
    wealth = (1 + data).cumprod()

    fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
    for name in wealth.columns:
        ax.plot(wealth.index, wealth[name], color=COLOURS[name], linewidth=2,
                label=LABELS[name])
        ax.annotate(f"{wealth[name].iloc[-1]:.2f}", (wealth.index[-1], wealth[name].iloc[-1]),
                    xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=9, color=TEXT)
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(0.5, 1.0, 2.0)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.2f}".rstrip("0").rstrip(".")))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    _style(ax, f"Growth of $1 invested in {start:%B %Y}", "Value (log scale)")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def returns_by_sentiment(by_regime: pd.DataFrame, path: Path) -> None:
    """Average monthly excess return after low, mid, and high sentiment months."""
    regimes = ["low", "mid", "high"]
    data = by_regime.reindex(regimes)
    x = np.arange(len(regimes))
    width = 0.36

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    for i, name in enumerate(["value", "benchmark"]):
        bars = ax.bar(x + (i - 0.5) * (width + 0.02), data[name], width,
                      color=COLOURS[name], label=LABELS[name])
        for bar, v in zip(bars, data[name]):
            if pd.notna(v):
                ax.annotate(f"{v:.2%}", (bar.get_x() + bar.get_width() / 2, v),
                            xytext=(0, 3 if v >= 0 else -11), textcoords="offset points",
                            ha="center", fontsize=8, color=TEXT)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.set_xticks(x, ["After low\nsentiment", "After mid\nsentiment", "After high\nsentiment"])
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=1))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    _style(ax, "Average monthly return above the T-bill rate", "Excess return per month")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def positions_chart(weights: pd.DataFrame, path: Path) -> None:
    """Long, short, or no position in each contract, month by month."""
    held = weights[(weights != 0).any(axis=1)]
    grid = np.sign(held.T.values)  # -1 short, 0 none, +1 long
    cmap = ListedColormap([COLOURS["benchmark"], NEUTRAL, COLOURS["value"]])

    fig, ax = plt.subplots(figsize=(9, 0.45 * len(held.columns) + 1.4), dpi=150)
    ax.imshow(grid, aspect="auto", cmap=cmap, vmin=-1, vmax=1, interpolation="nearest")
    ax.set_yticks(range(len(held.columns)),
                  [c.replace("_", " ").capitalize() for c in held.columns])
    years = held.index.year
    ticks = [i for i in range(len(years)) if i == 0 or years[i] != years[i - 1]]
    ticks = ticks[::2]
    ax.set_xticks(ticks, [str(years[i]) for i in ticks])
    _style(ax, "Positions each month")
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.legend(handles=[Patch(color=COLOURS["value"], label="Long (cheap)"),
                       Patch(color=COLOURS["benchmark"], label="Short (expensive)")],
              frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, -0.12), ncol=2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def make_figures(returns: pd.DataFrame, by_regime: pd.DataFrame, weights: pd.DataFrame,
                 out_dir: str | Path) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cumulative_returns(returns, out / "cumulative_returns.png")
    returns_by_sentiment(by_regime, out / "returns_by_sentiment.png")
    positions_chart(weights, out / "positions.png")
