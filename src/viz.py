"""Shared chart style and helpers (one colour per channel, thin marks, light grid)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID, NAVY, TEAL = "#191919", "#666666", "#E3E6EC", "#1F3864", "#1B7F79"
CHANNEL_COLORS = {"Referral": "#257de0", "Agent": "#f47230", "Organic": "#00b894",
                  "Search": "#f2a600", "Paid Social": "#ee7fac"}
CHANNEL_ORDER = ["Referral", "Agent", "Organic", "Search", "Paid Social"]
FIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "figures")


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.spines.top": False,
        "axes.spines.right": False, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "figure.dpi": 100, "savefig.dpi": 140, "savefig.bbox": "tight", "figure.facecolor": "white"})


def save(fig, name):
    os.makedirs(FIG_DIR, exist_ok=True)
    path = os.path.join(FIG_DIR, name + ".png")
    fig.savefig(path)
    plt.close(fig)
    return path


def bar_labels(ax, bars, fmt="{:.0f}", pad=3):
    for b in bars:
        ax.annotate(fmt.format(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", fontsize=9, color=INK, xytext=(0, pad), textcoords="offset points")
