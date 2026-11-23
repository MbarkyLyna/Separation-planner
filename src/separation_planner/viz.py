"""Wave-plan figure (matplotlib, optional dependency)."""
def plot_waves(res, path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    G, S, seq = res["G"], res["S"], res["seq"]; col = {"application": "#2b6cb0", "datastore": "#d69e2e", "infrastructure": "#718096"}
    pos = {}
    for w in seq["waves"]:
        for i, m in enumerate(sorted(w["members"], key=lambda x: (G.nodes[x]["kind"], x))): pos[m] = (w["wave"], -i)
    fig, ax = plt.subplots(figsize=(15, 8))
    for u, v in S.edges():
        (x1, y1), (x2, y2) = pos[v], pos[u]
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-", color="#cbd5e0", lw=0.5, alpha=0.7))
    for m, (x, y) in pos.items():
        inscc = any(m in c for c in seq["sccs"])
        ax.scatter(x, y, s=520, c=col[G.nodes[m]["kind"]], edgecolors="#c53030" if inscc else "white", linewidths=2.5 if inscc else 1, zorder=3)
        ax.text(x, y, m, ha="center", va="center", color="white", fontsize=7, zorder=4, weight="bold")
    ax.set_xticks([w["wave"] for w in seq["waves"]]); ax.set_xticklabels([f"Wave {w['wave']}\n{res['tsa']['wave_dates'][w['wave']]}" for w in seq["waves"]], fontsize=8)
    ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
    ax.set_title("Separation waves  (blue=application, amber=datastore, grey=infrastructure; red ring = circular-dependency cluster)", fontsize=10)
    plt.tight_layout(); plt.savefig(path, dpi=130); plt.close()
