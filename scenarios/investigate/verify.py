"""Checks the newest run of an investigation: python verify.py read-only|writes (items.sql), resilience, encoding,
loops, edges, checks"""
import csv
import json
import sys
from pathlib import Path

mode = sys.argv[1]
stem = {"resilience": "resilience", "encoding": "encoding", "loops": "loops", "edges": "edges",
        "checks": "checks"}.get(mode, "items")
runs = sorted(p for p in Path("investigations/runs/" + stem).iterdir() if p.is_dir())
folder = runs[-1]
run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
steps = {step["name"]: step for step in run["steps"]}
problems = []


def expect(condition, text):
    if not condition:
        problems.append(text)


def rows(name):
    with open(str(folder / name), encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


def finish():
    print("verify %s: %s" % (mode, "ok" if not problems else "; ".join(problems)))
    sys.exit(1 if problems else 0)


if mode == "encoding":
    expect(rows("czech.csv") == [["who", "same", "literal_same"], ["Žluťoučký", "t", "t"]],
           "czech %r" % rows("czech.csv"))
    finish()

if mode == "loops":
    group, listed = run["loops"]
    expect(group["labels"] == ["0", "1", "2"] and group["columns"] == ["n", "email"], "loop rows %r" % group)
    expect(listed["source"] == "param" and listed["param"] == "groups" and listed["labels"] == ["4", "5"], "listed loop %r" % listed)
    loop_rows = rows("foreach_group.csv")
    expect(loop_rows[0] == ["n", "email"] and all(row[1].startswith("#") for row in loop_rows[1:]),
           "loop csv %r" % loop_rows)
    expect(rows("count.1.csv") == [["items"], ["43"]], "count for n=1")
    expect(run["metrics"].get("count.items{n=0}") == 42 and run["metrics"].get("listed.items{n=5}") == 43,
           "metrics %r" % {key: value for key, value in run["metrics"].items() if "items" in key})
    # the row's email reaches the SQL unmasked and is masked again in the result: the same hash
    expect(rows("uses-the-row.2.csv")[1][0] == loop_rows[3][1], "masked loop value")
    skipped = [step for step in run["steps"] if step["status"] == "skipped"]
    expect(len(skipped) == 1 and skipped[0]["label"] == "1"
           and skipped[0]["error"] == "required step not-for-1 [n=1] failed", "skipped %r" % skipped)
    report = (folder / "report.md").read_text(encoding="utf-8")
    expect("## foreach group (line 8)" in report and "| n | email | status | time | rows | items | result |" in report
           and "## 2. count [n=1]" in report, "report")
    finish()

if mode == "checks":
    expect(run["run"]["status"] == "ok" and run["run"]["checks"] == {"ok": 4, "warn": 2, "bad": 1, "missing": 1},
           "run %r" % {key: run["run"].get(key) for key in ("status", "checks")})
    graded = {(step["name"], step.get("label"), check["metric"]): check["status"]
              for step in run["steps"] for check in step.get("checks") or []}
    expect(graded == {("totals", None, "items"): "ok", ("totals", None, "n_sum"): "bad",
                      ("totals", None, "duration_ms"): "ok", ("totals", None, "nothing_here"): "missing",
                      ("empty-list", None, "rows"): "ok", ("not-empty", None, "rows"): "warn",
                      ("per-n", "0", "items"): "ok", ("per-n", "1", "items"): "warn"}, "graded %r" % graded)
    bad = [check for check in steps["totals"]["checks"] if check["metric"] == "n_sum"][0]
    expect(bad["value"] == 903 and bad["thresholds"] == [{"level": "bad", "op": ">", "value": 900}], "n_sum %r" % bad)
    # an expected column is a metric even without the metric setting; files have no number prefix
    expect(run["metrics"].get("per-n.items{n=1}") == 43 and (folder / "totals.csv").is_file(),
           "metrics %r" % sorted(run["metrics"]))
    report = (folder / "report.md").read_text(encoding="utf-8")
    expect("## Checks" in report and "| n_sum | 903 | bad>900 | **bad** |" in report
           and "Every item counted" in report, "report")
    finish()

if mode == "edges":
    expect(run["run"]["status"] == "failed" and run["run"]["stopped"] == "required step needs-writes was skipped",
           "status %r" % {key: run["run"][key] for key in ("status", "stopped")})
    # a line break in a loop value reaches the step as it is (not as a second line of the psql file)
    expect(rows("echo-note.Acme_Corp.csv") == [["note", "len"], ["first\nsecond", "12"]],
           "line break %r" % rows("echo-note.Acme_Corp.csv"))
    expect(rows("echo-note.Acme_Corp-2.csv") == [["note", "len"], ["x", "1"]], "the second Acme_Corp file")
    emails = run["run"]["params"]["emails"].split(", ")
    expect(len(emails) == 2 and all(item.startswith("#") for item in emails), "params %r" % run["run"]["params"])
    expect(run["loops"][1]["labels"] == emails, "loop labels %r" % run["loops"][1]["labels"])
    for name in ("run.json", "report.md"):
        expect("@example.com" not in (folder / name).read_text(encoding="utf-8"), "an address in " + name)
    finish()

if mode == "resilience":
    separators = rows("separators-in-data.csv")
    expect(separators[0] == ["tricky", "stx", "nothing", "email"] and len(separators[1]) == 4
           and separators[1][:3] == ["a\x1fb", "\x02", ""] and separators[1][3].startswith("#"),
           "separators %r" % separators)
    expect(rows("footer-lookalike.csv") == [["x"], ["(1 row)"], ["(2 rows)"], ["last"]],
           "footer %r" % rows("footer-lookalike.csv"))
    expect(steps["division"]["sqlstate"] == "22012" and steps["division"]["exit_code"] == 3, "division")
    expect(steps["custom-error"]["sqlstate"] == "XX999" and "custom failure" in steps["custom-error"]["error"], "custom")
    expect(steps["quits"]["status"] == "error" and "stopped before its end" in steps["quits"]["error"], "quits")
    other = steps["other-output"]
    expect(other["status"] == "ok" and other["output"] == ["hello", "7"] and (folder / "other-output.out.txt").is_file(),
           "other output %r" % other.get("output"))
    expect(steps["prompt"]["status"] == "error", "prompt")
    notices = steps["notices"]
    expect(len(notices["messages"]) == 200 and notices["messages_dropped"] == 100, "notices")
    second = steps["second-run-fails"]
    expect(second["status"] == "error" and second["failed_run"] == 2 and second["runs_ms"] and len(second["runs_ms"]) == 1,
           "second run %r" % {key: second.get(key) for key in ("status", "failed_run", "runs_ms")})
    expect(steps["still-running"]["status"] == "ok", "still running")
    report = (folder / "report.md").read_text(encoding="utf-8")
    expect("SQLSTATE 22012" in report and "Messages (the first 200 of 300)" in report and "Other output" in report,
           "report")
    finish()

expect(Path(str(folder) + ".zip").is_file(), "no zip next to the folder")
expect(run["investigation"]["title"] == "Item lookups", "title")
expect(run["run"]["params"] == {"who": "tester", "min_n": "3"}, "params %r" % run["run"]["params"])
expect(run["database"].get("server_version_num", 0) >= 100000, "server version")
expect("settings" in run["database"] and "work_mem" in run["database"]["settings"], "settings")
listing = steps["listing"]
expect(listing["status"] == "ok" and listing["rows"] == 172, "listing rows %r" % listing.get("rows"))
expect(listing["result_sets"][0]["stored"] == 5 and listing["result_sets"][0]["masked"] == ["email"], "listing limit/mask")
rows = (folder / "listing.csv").read_text(encoding="utf-8").splitlines()
expect(len(rows) == 6 and rows[1].startswith("3,#") and "@" not in "".join(rows), "listing csv %r" % rows[:2])
variables = (folder / "variables.csv").read_text(encoding="utf-8").splitlines()
expect(variables == ["who,approle,same_db,nothing", "tester,probe_app,t,"], "variables %r" % variables)
plan = steps["plan"]
expect(plan["status"] == "ok" and "execution_ms" in plan["plan"] and (folder / "plan.plan.txt").is_file(), "plan")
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
finish()
