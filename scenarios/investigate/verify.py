"""Checks the newest run of investigations/items.sql: python verify.py read-only|writes"""
import json
import sys
from pathlib import Path

mode = sys.argv[1]
runs = sorted(p for p in Path("investigations/runs/items").iterdir() if p.is_dir())
folder = runs[-1]
run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
steps = {step["name"]: step for step in run["steps"]}
problems = []


def expect(condition, text):
    if not condition:
        problems.append(text)


expect(Path(str(folder) + ".zip").is_file(), "no zip next to the folder")
expect(run["investigation"]["title"] == "Item lookups", "title")
expect(run["run"]["params"] == {"who": "tester", "min_n": "3"}, "params %r" % run["run"]["params"])
expect(run["database"].get("server_version_num", 0) >= 100000, "server version")
expect("settings" in run["database"] and "work_mem" in run["database"]["settings"], "settings")
listing = steps["listing"]
expect(listing["status"] == "ok" and listing["rows"] == 172, "listing rows %r" % listing.get("rows"))
expect(listing["result_sets"][0]["stored"] == 5 and listing["result_sets"][0]["masked"] == ["email"], "listing limit/mask")
rows = (folder / "01_listing.csv").read_text(encoding="utf-8").splitlines()
expect(len(rows) == 6 and rows[1].startswith("3,#") and "@" not in "".join(rows), "listing csv %r" % rows[:2])
variables = (folder / "02_variables.csv").read_text(encoding="utf-8").splitlines()
expect(variables == ["who,approle,same_db,nothing", "tester,probe_app,t,"], "variables %r" % variables)
plan = steps["plan"]
expect(plan["status"] == "ok" and "execution_ms" in plan["plan"] and (folder / "03_plan.plan.txt").is_file(), "plan")
timing = steps["timing"]
expect(len(timing.get("runs_ms", [])) == 3 and "min_ms" in timing, "timing runs %r" % timing.get("runs_ms"))
expect(run["metrics"].get("totals.items") == 300 and run["metrics"].get("totals.n_sum") == 903, "metrics")
expect("totals.label" not in run["metrics"], "text column became a metric")
expect(steps["broken"]["status"] == "error" and "items.sql:" in steps["broken"]["error"], "broken")
expect("read-only transaction" in (steps["write-attempt"]["error"] or ""), "write-attempt")
report = (folder / "report.md").read_text(encoding="utf-8")
expect("# Item lookups" in report and "masked: email" in report and "showing 5 of 172 rows" in report, "report")
if mode == "read-only":
    expect(steps["cleanup"]["status"] == "skipped" and steps["vacuum"]["status"] == "skipped", "writes ran")
else:
    expect(steps["cleanup"]["status"] == "ok" and steps["cleanup"]["tags"] == ["DELETE 3"], "cleanup %r" % steps["cleanup"])
    expect(steps["vacuum"]["status"] == "ok", "vacuum %r" % steps["vacuum"].get("error"))
print("verify %s: %s" % (mode, "ok" if not problems else "; ".join(problems)))
sys.exit(1 if problems else 0)
