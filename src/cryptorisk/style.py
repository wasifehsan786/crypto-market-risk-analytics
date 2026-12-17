"""Chart style shared by the notebooks: the same dark palette as the dashboard and the site."""
import matplotlib.pyplot as plt

BG, CARD, GRID = "#131722", "#1E222D", "#2A2E39"
INK, MUTED = "#E8EAF0", "#787B86"
BTC, BLUE, POS, NEG = "#F7931A", "#2962FF", "#26A69A", "#EF5350"
ACCENT, AMBER, SOFT, NEUTRAL = "#2962FF", "#F59E0B", "#B2B5BE", "#5D606B"
CYCLES = ["#5D606B", "#8E929C", "#C3C6CE", "#2962FF"]


def apply() -> None:
    plt.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": CARD, "savefig.facecolor": BG,
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.titlecolor": INK, "axes.titlesize": 12,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.6, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
        "legend.labelcolor": MUTED, "font.size": 10, "figure.dpi": 110,
        "axes.spines.top": False, "axes.spines.right": False,
    })
