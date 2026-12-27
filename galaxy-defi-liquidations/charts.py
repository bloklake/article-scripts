"""Article chart: collateral seized per hour, Dec 3 to 5 UTC."""

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID, TEAL, SURF = "#18181b", "#71717a", "#e4e4e7", "#0d9488", "#ffffff"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.edgecolor": GRID,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
    }
)
d = dict(
    duckdb.sql(
        "select floor((ts-epoch(timestamp '2026-12-03'))/3600)::int h,sum(col_usd)/1e6 from 'data/liquidations.parquet' where h between 0 and 71 group by 1"
    ).fetchall()
)
v = [d.get(h, 0) for h in range(72)]
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.bar(range(72), v, width=0.8, color=TEAL, zorder=3)
for h in sorted(range(72), key=lambda h: -v[h])[:3]:
    ax.text(h, v[h] + 3, f"${v[h]:.0f}M", ha="center", color=INK, fontweight="bold")
for x in (24, 48):
    ax.axvline(x - 0.5, color=GRID, lw=1, zorder=1)
ax.set_xticks(range(0, 72, 12), ["Dec 3\n00:00", "12:00", "Dec 4\n00:00", "12:00", "Dec 5\n00:00", "12:00"])
ax.set_ylim(0, 200)
ax.set_yticks([0, 50, 100, 150, 200], ["$0", "$50M", "$100M", "$150M", "$200M"])
ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
ax.tick_params(length=0)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.set_title(
    "Collateral seized per hour on four Ethereum lending apps (UTC)",
    loc="left",
    fontsize=12,
    color=INK,
    pad=12,
)
fig.tight_layout()
fig.savefig("results/chart-seized-per-hour.png", dpi=160)
