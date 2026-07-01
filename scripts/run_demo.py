"""End to end: classify movement, park the tail, slot forward items, plot, export."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from home_engine import generate, compare, forward_view

ASSETS = pathlib.Path(__file__).resolve().parents[1] / "assets"
DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
PALETTE = ["#0055FF", "#E2AD28", "#4CAE4F", "#E92063"]
INK, MUTED = "#1A1A1A", "#999999"


def main():
    d = generate()
    tbl, eng, fc = compare(d)
    print("=== forward-item assignment: floor vs engine vs baseline ===")
    print(tbl.to_string())
    print(f"\nforward: {eng['n_forward']} (new: {eng['n_new']}) | storage (dead+slow): {eng['n_storage']}"
          f" | first-choice: {fc:.1%}")
    print("\nbuckets:", d["items"]["movement_bucket"].value_counts().to_dict())
    print("\nloads:")
    print(eng["loads"].to_string(index=False))

    mask, fwd_items, ashares, fwd, dist = forward_view(d)
    regions = d["regions"]
    names = fwd["building"].to_numpy()
    assign = eng["assign"]
    is_new = (fwd_items["placement_class"] == "new").to_numpy()
    centroids = ashares @ regions[["x", "y"]].to_numpy()
    reg_demand = (fwd_items["demand"].to_numpy()[:, None] * ashares).sum(axis=0)

    fig, ax = plt.subplots(1, 2, figsize=(13, 5.2))

    labels = ["unconstrained\nfloor", "engine", "balanced\nbaseline"]
    vals = [tbl.loc["unconstrained floor", "total_cost"], tbl.loc["engine", "total_cost"],
            tbl.loc["balanced baseline", "total_cost"]]
    ax[0].bar(labels, vals, color=[MUTED, PALETTE[0], PALETTE[1]])
    ax[0].axhline(vals[0], color=MUTED, ls="--", lw=1)
    for i, v in enumerate(vals):
        ax[0].text(i, v + max(vals) * 0.015, f"{v:,.0f}", ha="center", color=INK, fontsize=10)
    ax[0].set_title("Total fulfillment cost, forward items (lower is better)")
    ax[0].set_ylabel("cost"); ax[0].set_ylim(0, max(vals) * 1.15)
    ax[0].spines[["top", "right"]].set_visible(False)
    ax[0].text(1, vals[1] * 0.5, f"{tbl.loc['engine','gap_to_floor']}\nabove floor,\nfeasible",
               ha="center", color="white", fontsize=9, weight="bold")

    jit = np.random.default_rng(7).normal(0, 3.2, centroids.shape)
    pts = centroids + jit
    ax[1].scatter(regions["x"], regions["y"], s=reg_demand * 0.9, c="#ECECEC",
                  edgecolors="#CFCFCF", zorder=1)
    for bi in range(len(names)):
        m = (assign == bi) & ~is_new
        ax[1].scatter(pts[m, 0], pts[m, 1], s=16, c=PALETTE[bi], alpha=0.6, zorder=2)
    for bi in range(len(names)):                          # new items ringed to show provisional
        m = (assign == bi) & is_new
        ax[1].scatter(pts[m, 0], pts[m, 1], s=30, c=PALETTE[bi], alpha=0.9,
                      edgecolors=INK, linewidths=0.8, zorder=3)
    for bi in range(len(names)):
        row = fwd.iloc[bi]
        ax[1].scatter(row["x"], row["y"], marker="s", s=260, c=PALETTE[bi],
                      edgecolors=INK, linewidths=1.5, zorder=4)
        ax[1].annotate(names[bi], (row["x"], row["y"]), textcoords="offset points",
                       xytext=(0, 13), ha="center", fontsize=9, weight="bold", zorder=5)
    stor = eng["loads"].set_index("building").loc["STORAGE"]
    ax[1].text(0.02, 0.02,
               f"STORAGE (off demand plane)\n{eng['n_storage']} dead + slow items, no policy\n"
               f"ringed dots = {eng['n_new']} new items, provisional home",
               transform=ax[1].transAxes, fontsize=8.5, color="#555555", va="bottom", ha="left",
               bbox=dict(boxstyle="round,pad=0.4", fc="#F2F2F2", ec="#CCCCCC"))
    ax[1].set_title("Forward items homed by demand geography")
    ax[1].set_xlim(0, 100); ax[1].set_ylim(0, 100)
    ax[1].set_xticks([]); ax[1].set_yticks([])
    for s in ax[1].spines.values():
        s.set_edgecolor("#CCCCCC")
    plt.tight_layout(); plt.savefig(ASSETS / "home_assignment.png", dpi=130); plt.close()
    print("\nSaved assets/home_assignment.png")

    eng["table"].to_csv(DATA / "home_assignment_sample.csv", index=False)
    eng["loads"].to_csv(DATA / "building_loads_sample.csv", index=False)
    print("Exported home_assignment_sample.csv and building_loads_sample.csv")


if __name__ == "__main__":
    main()
