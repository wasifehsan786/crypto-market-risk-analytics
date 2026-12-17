"""Chart style shared by the notebooks: the same dark palette as the dashboard and the site."""
import matplotlib.pyplot as plt

BG, CARD, GRID = "#0B0F14", "#121821", "#263241"
INK, MUTED = "#F8FAFC", "#94A3B8"
BTC, BLUE, POS, NEG = "#F7931A", "#38BDF8", "#22C55E", "#EF4444"
CYCLES = ["#64748B", "#38BDF8", "#22C55E", "#F7931A"]


def apply() -> None:
    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": CARD, "savefig.facecolor": BG,
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.titlecolor": INK, "axes.titlesize": 12,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.6, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
        "legend.labelcolor": MUTED, "font.size": 10, "figure.dpi": 110,
        "axes.spines.top": False, "axes.spines.right": False,
    })
