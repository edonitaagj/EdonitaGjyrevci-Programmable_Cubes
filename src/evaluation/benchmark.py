"""Krahasimi i të gjitha algoritmeve në të tri problemet (benchmark).

Nuk ekzekuton asnjë algoritëm: lexon zgjidhjet e ruajtura te results/<problemi>/<algoritmi>.json
dhe nxjerr:
  - një tabelë në terminal dhe te results/benchmark.md (gati për raportin),
  - një grafik te results/benchmark.png (fitness-i i secilit algoritëm për secilin problem,
    me vijën e vendit të parë në tabelën publike të ESA-s).

Me --verify, çdo zgjidhje rilojhet në simulatorin zyrtar të ESA-s dhe fitness-i rillogaritet
me UDP-në e tyre (zgjat pak më shumë, sidomos për Enterprise).

Përdorimi:  python -m src.evaluation.benchmark [--verify]
"""
import json
import os
import sys

from src.config import PROBLEM_NAMES, RESULTS_DIR, get_setup

ALGORITHMS = [("greedy", "Greedy"), ("lookahead", "Lookahead"), ("ils", "ILS"),
              ("hybrid", "Hybrid"), ("brkga", "BRKGA"), ("tunnel", "Tunnel LNS")]

# Vendi i parë në tabelat publike të ESA-s (optimise.esa.int, parë më 04.12.2026)
LEADERBOARD_TOP = {"ISS": -0.991, "JWST": -0.982, "Enterprise": -0.986}


def load_results():
    """{problemi: {algoritmi: rezultati i ruajtur}} për skedarët që ekzistojnë."""
    out = {}
    for p in PROBLEM_NAMES:
        out[p] = {}
        for key, _ in ALGORITHMS:
            path = os.path.join(RESULTS_DIR, p, key + ".json")
            if os.path.exists(path):
                with open(path) as f:
                    out[p][key] = json.load(f)
    return out


def verify(results):
    """Rillogarit fitness-in e çdo zgjidhjeje me kodin zyrtar të ESA-s."""
    from src.chromosome import to_chromosome
    from src.data_loader import load_problem, load_udp, official_fitness
    for p, algos in results.items():
        data, setup, udp = load_problem(p), get_setup(p), load_udp(p)
        for key, r in algos.items():
            f = official_fitness(udp, to_chromosome(r["moves"], setup["max_cmds"]), data["init_pos"])
            ok = abs(f - r["fitness"]) < 1e-9
            print(f"  {p:10s} {key:10s} fitness zyrtar {f:.4f}  {'OK' if ok else 'NDRYSHON nga i ruajturi!'}")
            r["fitness"] = f


def table(results):
    """Tabela markdown: një rresht për algoritëm, kolona fitness / kube / komanda për çdo problem."""
    head = "| Algoritmi | " + " | ".join(f"{p} fitness | {p} kube | {p} komanda" for p in PROBLEM_NAMES) + " |"
    sep = "|" + "---|" * (1 + 3 * len(PROBLEM_NAMES))
    rows = [head, sep]
    best = {p: min((r["fitness"] for r in results[p].values()), default=None) for p in PROBLEM_NAMES}
    for key, name in ALGORITHMS:
        cells = []
        for p in PROBLEM_NAMES:
            r = results[p].get(key)
            if r is None:
                cells += ["–", "–", "–"]
                continue
            f = f"{r['fitness']:.4f}"
            if r["fitness"] == best[p]:
                f = f"**{f}**"
            cells += [f, f"{r['correct']}/{r['num_cubes']}", str(r["cmds"])]
        rows.append(f"| {name} | " + " | ".join(cells) + " |")
    rows.append("| Vendi 1 në ESA | " + " | ".join(f"{LEADERBOARD_TOP[p]:.3f} | – | –" for p in PROBLEM_NAMES) + " |")
    return "\n".join(rows)


def chart(results, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid = "#1f2937", "#6b7280", "#e5e7eb"
    best_color, other_color, top_color = "#2e3a4e", "#a8b3c7", "#b45309"
    fig, axes = plt.subplots(1, len(PROBLEM_NAMES), figsize=(12, 3.8), sharey=True)
    names = [name for _, name in ALGORITHMS]
    for ax, p in zip(axes, PROBLEM_NAMES):
        vals = [-results[p][k]["fitness"] if k in results[p] else None for k, _ in ALGORITHMS]
        present = [v for v in vals if v is not None]
        best = max(present) if present else None
        for i, v in enumerate(vals):
            if v is None:
                ax.text(0.505, i, "pa rezultat", va="center", fontsize=8, color=muted)
                continue
            is_best = v == best
            ax.barh(i, v, height=0.62, color=best_color if is_best else other_color)
            ax.text(v - 0.006, i, f"{-v:.4f}", va="center", ha="right", fontsize=8,
                    color="white" if is_best else ink, fontweight="bold" if is_best else "normal")
        top = -LEADERBOARD_TOP[p]
        ax.axvline(top, color=top_color, linewidth=1.2, linestyle=(0, (4, 3)))
        ax.text(top, -0.85, f"vendi 1 ESA\n{LEADERBOARD_TOP[p]:.3f}", ha="center", va="bottom",
                fontsize=7.5, color=top_color)
        ax.set_xlim(0.5, 1.06)
        ax.set_title(p, fontsize=11, color=ink, loc="left", pad=22)
        ax.grid(axis="x", color=grid, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=muted, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(grid)
        ax.set_xlabel("|fitness| (më e madhe = më mirë)", fontsize=8, color=muted)
    axes[0].set_yticks(range(len(names)))
    axes[0].set_yticklabels(names, fontsize=9, color=ink)
    axes[0].invert_yaxis()
    fig.suptitle("Fitness-i i algoritmeve në tri problemet e Programmable Cubes", fontsize=12,
                 color=ink, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def metric_chart(results, path, title, xlabel, value, fmt, limit=None):
    """Figurë me 3 panele (një për problem): një shtyllë për algoritëm për një masë të dhënë."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, grid = "#1f2937", "#6b7280", "#e5e7eb"
    bar_color = "#2e3a4e"
    fig, axes = plt.subplots(1, len(PROBLEM_NAMES), figsize=(12, 3.6), sharey=True)
    names = [name for _, name in ALGORITHMS]
    for ax, p in zip(axes, PROBLEM_NAMES):
        vals = [value(results[p][k], p) if k in results[p] else None for k, _ in ALGORITHMS]
        top = limit(p) if limit else max(v for v in vals if v is not None) * 1.12
        for i, v in enumerate(vals):
            if v is None:
                ax.text(top * 0.01, i, "pa rezultat", va="center", fontsize=8, color=muted)
                continue
            ax.barh(i, v, height=0.62, color=bar_color)
            inside = v > top * 0.25
            ax.text(v - top * 0.01 if inside else v + top * 0.01, i, fmt(v), va="center",
                    ha="right" if inside else "left", fontsize=8, color="white" if inside else ink)
        ax.set_xlim(0, top)
        ax.set_title(p, fontsize=11, color=ink, loc="left")
        ax.grid(axis="x", color=grid, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=muted, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(grid)
        ax.set_xlabel(xlabel, fontsize=8, color=muted)
    axes[0].set_yticks(range(len(names)))
    axes[0].set_yticklabels(names, fontsize=9, color=ink)
    axes[0].invert_yaxis()
    fig.suptitle(title, fontsize=12, color=ink, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    results = load_results()
    if "--verify" in sys.argv:
        print("Verifikimi me kodin zyrtar të ESA-s:")
        verify(results)
    md = table(results)
    print("\n" + md + "\n")
    best_lines = []
    for p in PROBLEM_NAMES:
        if results[p]:
            key, r = min(results[p].items(), key=lambda kv: kv[1]["fitness"])
            line = (f"- {p}: më i miri {dict(ALGORITHMS)[key]} — fitness {r['fitness']:.4f}, "
                    f"{r['correct']}/{r['num_cubes']} kube, {r['cmds']} komanda "
                    f"(vendi 1 në ESA: {LEADERBOARD_TOP[p]:.3f})")
            best_lines.append(line)
            print(line)
    with open(os.path.join(RESULTS_DIR, "benchmark.md"), "w", encoding="utf-8") as f:
        f.write("# Krahasimi i algoritmeve\n\n" + md + "\n\n" + "\n".join(best_lines) + "\n")
    chart(results, os.path.join(RESULTS_DIR, "benchmark.png"))
    metric_chart(results, os.path.join(RESULTS_DIR, "benchmark_kubet.png"),
                 "Kubet e vendosura saktë sipas algoritmit", "kube të sakta (%)",
                 lambda r, p: 100 * r["correct"] / r["num_cubes"], lambda v: f"{v:.1f}%",
                 limit=lambda p: 100)
    metric_chart(results, os.path.join(RESULTS_DIR, "benchmark_komandat.png"),
                 "Numri i komandave sipas algoritmit", "komanda (më pak = më mirë)",
                 lambda r, p: r["cmds"], lambda v: f"{v:,.0f}".replace(",", " "))
    print("\nruajtur te " + ", ".join(os.path.relpath(os.path.join(RESULTS_DIR, f)) for f in
          ("benchmark.md", "benchmark.png", "benchmark_kubet.png", "benchmark_komandat.png")))


if __name__ == "__main__":
    main()