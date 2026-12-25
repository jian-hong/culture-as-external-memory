"""Shared NeurIPS-style matplotlib settings for every paper in the pipeline.
Usage:  from rp.plotstyle import use, PALETTE, COL_W, HALF_W, panel_label, savefig
Vector PDFs, serif (STIX = Times-compatible, matches the NeurIPS Times body font), Okabe-Ito colour-blind-safe palette."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Okabe & Ito (2008) colour-blind-safe palette (black dropped as a series colour)
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"]
GREY = "#7F7F7F"
COL_W = 5.5     # NeurIPS \textwidth in inches (single-column layout)
HALF_W = 2.7    # one of two side-by-side panels

RC = {
    "font.family": "serif", "font.serif": ["STIXGeneral", "Times New Roman", "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "lines.linewidth": 1.0, "errorbar.capsize": 1.8, "axes.grid": True, "grid.color": "#E5E5E5",
    "grid.linewidth": 0.5, "axes.axisbelow": True, "pdf.fonttype": 42, "ps.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "figure.dpi": 150,
}

def use():
    plt.rcParams.update(RC)
    plt.rcParams["axes.prop_cycle"] = matplotlib.cycler(color=PALETTE)

def panel_label(ax, text, x=-0.12, y=1.04):
    ax.text(x, y, text, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom", ha="left")

def savefig(fig, path_no_ext):
    """Save vector PDF (for LaTeX) and a 200-dpi PNG (for posts/README)."""
    fig.savefig(path_no_ext + ".pdf")
    fig.savefig(path_no_ext + ".png", dpi=200)
    plt.close(fig)
