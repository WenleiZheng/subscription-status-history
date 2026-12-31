"""Draw the README figure by rebuilding the dbt project: python scripts/make_figures.py.

Needs matplotlib and the packages in requirements.txt (with `dbt` on the PATH).
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, GREY, INK, MUTED = "#257de0", "#f47230", "#c4c4c4", "#191919", "#666666"


def build():
    """Build a throwaway copy of the project, so the working tree stays untouched."""
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        ignore = shutil.ignore_patterns(".git", ".venv", "target", "logs", "*.duckdb")
        shutil.copytree(ROOT, project, ignore=ignore)
        for command in ("build", "compile"):
            subprocess.run(["dbt", command, "--profiles-dir", "."], cwd=project, check=True)
        naive = (project / "target/compiled/subscriptions/analyses/naive_population.sql").read_text()
        with duckdb.connect(str(project / "subscriptions.duckdb"), read_only=True) as db:
            total = db.sql("select count(*) from organization_status").fetchall()[0][0]
            kept = db.sql(f"select count(distinct organization_id) from ({naive})").fetchall()[0][0]
            # Missing customers, split as in the README: no account, or an account but no events.
            no_events, no_account = db.sql(
                "select count(*) filter (where accounts > 0 and status_source <> 'events'), "
                "count(*) filter (where accounts = 0) "
                "from organization_status "
                f"where organization_id not in (select organization_id from ({naive}))"
            ).fetchall()[0]
    if kept + no_events + no_account != total:
        raise SystemExit("the missing customers are not fully explained")
    return total, kept, no_events, no_account


def main():
    total, kept, no_events, no_account = build()
    plt.rcParams.update({"font.size": 11, "text.color": INK, "xtick.color": MUTED,
                         "ytick.color": INK})
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    ax.barh(1, kept, color=GREY, height=0.55)
    ax.barh(0, total, color=BLUE, height=0.55)
    ax.barh(1, no_events, left=kept, color=ORANGE, height=0.55)
    ax.barh(1, no_account, left=kept + no_events, color=ORANGE, height=0.55,
            edgecolor="white", linewidth=1.5)
    ax.text(kept / 2, 1, f"{kept} customers", ha="center", va="center")
    ax.text(total / 2, 0, f"{total} customers", ha="center", va="center", color="white")
    ax.text(kept + no_events / 2, 1, str(no_events), ha="center", va="center", color="white")
    ax.text(kept + no_events + no_account / 2, 1, str(no_account), ha="center", va="center",
            color="white")
    ax.annotate(f"missing: {no_events} with an account but no events,\n{no_account} with no account",
                xy=(kept + (no_events + no_account) / 2, 1.3), xytext=(total, 1.62),
                ha="right", va="center", fontsize=10,
                arrowprops={"arrowstyle": "-", "color": MUTED})
    ax.set_yticks([1, 0], ["naive inner joins", "organization_status"])
    ax.set_ylim(-0.45, 2.0)
    ax.set_xlim(0, total * 1.02)
    ax.set_xlabel("customer organisations reported (synthetic data)")
    ax.set_title(f"Inner joins silently lose {total - kept} of {total} customers", loc="left",
                 fontsize=12, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0)
    fig.tight_layout()
    out = ROOT / "docs" / "population.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=160, facecolor="white")


if __name__ == "__main__":
    main()
