#!/usr/bin/env python3
"""Run debee-database scenarios against debee.py / debee.sh / debee.ps1 and compare with scenario.json.

Every scenario is a small debee project. For each implementation it is copied to a temp dir, given a
.debee.env with the connection from this project's debee.env + .debee.env and its own database
(debee_check_<scenario>), then its steps are run and its checks queried. See README.md.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent
SCENARIOS_DIR = ROOT / "scenarios"
SMOKE = "smoke"  # the root project itself
PARITY = "parity"  # no database: the three scripts carry identical helper SQL and --llm text
SCRIPT_FILES = {"py": "debee.py", "sh": "debee.sh", "ps1": "debee.ps1"}
EXTRACTOR_FILE = "extract-db-objects.py"  # prepareVersionTable runs it from the project folder
TEMPLATE_FILE = Path("debee") / "version_table_template.html"  # relative to the debee repo and the project
HELPERS_FIRST_LINE = "-- debee test helpers (pg_temp, PostgreSQL 13+)"
HELPERS_LAST_LINE_PREFIX = "create function pg_temp.ctx_jsonb("
UPDATER_FIRST_LINE = "# debee updater: updateDebee and the update check (Python 3.7+, standard library only)"
UPDATER_LAST_LINE_PREFIX = "    sys.exit(main(sys.argv[1:]))"
CHECK_FIRST_LINE = "# debee checkProject: read-only checks of a debee project (Python 3.7+, standard library only)"
INVESTIGATE_FIRST_LINE = ("# debee investigate: runs the steps of investigation files and stores the results "
                          "(Python 3.7+, standard library only)")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
CONNECTION_KEYS = re.compile(r"^(PG[A-Z]+|DBCONNECTDB|DBPSQLFILE|DBPGRESTOREFILE)$")
ROOT_ONLY = ("scenarios", "check.py", "Makefile", "README.md", "CLAUDE.md", "scenario.json", ".editorconfig", ".gitignore")
STEP_TIMEOUT = 300
SCENARIO_KEYS = {"description", "since", "until", "env", "steps", "checks"}
STEP_KINDS = ("operations", "extractor", "script")  # exactly one per step
STEP_KEYS = {"name", *STEP_KINDS, "start", "end", "test_filter", "test_verbose", "sql", "sql_file", "to_version",
             "environment", "print_env", "export_env", "online", "investigation", "params", "allow_writes", "force", "yes", "env", "since", "until", "expect_exit", "expect_summary", "expect_output",
             "expect_no_output", "expect_files", "expect_no_files", "expect_file_contains", "expect_json_objects",
             "known_issue", "checks"}
CHECK_KEYS = {"name", "sql", "expect", "since", "until", "known_issue"}
# step key -> debee.sh / debee.py option, debee.ps1 parameter: options with a value, then switches (with their default)
VALUE_OPTIONS = [("start", "-s", "-UpdateStartNumber"), ("end", "-n", "-UpdateEndNumber"),
                 ("test_filter", "--test-filter", "-TestFilter"), ("sql", "--sql", "-Sql"),
                 ("sql_file", "--sql-file", "-SqlFile"), ("to_version", "--to-version", "-ToVersion"),
                 ("environment", "-e", "-Environment"), ("investigation", "--investigation", "-Investigation")]
SWITCH_OPTIONS = [("test_verbose", "--test-verbose", "-TestVerbose", False), ("force", "--force", "-Force", False),
                  ("print_env", "--print-env", "-PrintEnv", False), ("online", "--online", "-Online", False), ("export_env", "--export-env", "-ExportEnv", False),
                  ("allow_writes", "--allow-writes", "-AllowWrites", False),
                  ("yes", "-y", "-Yes", True)]

GREEN, RED, YELLOW, CYAN, NC = "\033[0;32m", "\033[0;31m", "\033[1;33m", "\033[0;36m", "\033[0m"
if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
    GREEN = RED = YELLOW = CYAN = NC = ""


# --------------------------------------------------------------------------- environment

def read_env(path: Path) -> dict:
    env = {}
    if not path.is_file():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip()
    return env


def connection_env() -> dict:
    merged = {**read_env(ROOT / "debee.env"), **read_env(ROOT / ".debee.env")}
    return {k: v for k, v in merged.items() if CONNECTION_KEYS.match(k)}


def clean_os_env() -> dict:
    """Parent PG* / DB* / DEBEE* variables must not leak into debee or psql: the env files are the only source.
    The daily update check is off (a step turns it on with DEBEEUPDATECHECK), so no step reaches GitHub."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PG", "DB", "DEBEE")) and k != "CI"}
    env["DEBEEUPDATECHECK"] = "false"
    return env


def expand_placeholders(value, placeholders: dict):
    """Every string in a step (keys of mappings too) with {impl}, {debee_root} and {debee_version} filled in"""
    if isinstance(value, str):
        for name, replacement in placeholders.items():
            value = value.replace("{" + name + "}", replacement)
        return value
    if isinstance(value, list):
        return [expand_placeholders(item, placeholders) for item in value]
    if isinstance(value, dict):
        return {expand_placeholders(key, placeholders): expand_placeholders(item, placeholders)
                for key, item in value.items()}
    return value


# --------------------------------------------------------------------------- processes

def run(cmd: list, merge_stderr: bool = False, **kwargs):
    """(exit code, stdout, stderr) as UTF-8 text; exit code None when the command could not run or timed out"""
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT if merge_stderr else subprocess.PIPE,
                              stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                              timeout=STEP_TIMEOUT, **kwargs)
        return proc.returncode, proc.stdout or "", proc.stderr or ""
    except subprocess.TimeoutExpired:
        return None, "", f"timed out after {STEP_TIMEOUT}s"
    except OSError as error:
        return None, "", f"cannot run {cmd[0]}: {error}"


# --------------------------------------------------------------------------- implementations

def find_powershell():
    return shutil.which("pwsh") or shutil.which("powershell")


def implementations(debee_dir: Path) -> dict:
    impls = {"py": [sys.executable, str(debee_dir / "debee.py")]}
    bash = shutil.which("bash")
    if bash and "system32" not in bash.lower():  # System32\bash.exe is WSL, not Git Bash
        impls["sh"] = [bash, (debee_dir / "debee.sh").as_posix()]
    ps = find_powershell()
    if ps:
        impls["ps1"] = [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command"]
    return impls


def ps_quote(value) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def build_command(impl: str, base: list, debee_dir: Path, step: dict) -> list:
    if "extractor" in step:
        # extract-db-objects.py directly (the same for every implementation)
        return [sys.executable, str(debee_dir / EXTRACTOR_FILE)] + step["extractor"]
    if "script" in step:
        # a Python script or -c code run in the working copy
        return [sys.executable] + step["script"]
    operations = step.get("operations", [])
    if impl == "ps1":
        # -File cannot pass an array to -Operations, so go through -Command
        parts = ["&", ps_quote(debee_dir / "debee.ps1")]
        if operations:
            parts += ["-Operations", ",".join(ps_quote(operation) for operation in operations)]
        parts += [part for key, _, parameter in VALUE_OPTIONS if key in step for part in (parameter, ps_quote(step[key]))]
        parts += [parameter for key, _, parameter, default in SWITCH_OPTIONS if step.get(key, default)]
        if step.get("params"):
            parts += ["-Param", ",".join(ps_quote(param) for param in step["params"])]
        return base + [" ".join(parts) + "; exit $LASTEXITCODE"]
    command = list(base) + (["-o", ",".join(operations)] if operations else [])
    command += [part for key, option, _ in VALUE_OPTIONS if key in step for part in (option, str(step[key]))]
    command += [option for key, option, _, default in SWITCH_OPTIONS if step.get(key, default)]
    command += [part for param in step.get("params", []) for part in ("--param", param)]
    return command


def version_cmd(impl: str, base: list, debee_dir: Path) -> list:
    if impl == "ps1":
        return base + [f"& {ps_quote(debee_dir / 'debee.ps1')} -Version; exit $LASTEXITCODE"]
    return base + ["-V"]


def parse_version(text: str):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(x) for x in m.groups()) if m else None


def version_applies(item: dict, version) -> bool:
    if version is None:
        return True
    since, until = parse_version(item.get("since")), parse_version(item.get("until"))
    return (since is None or version >= since) and (until is None or version <= until)


# --------------------------------------------------------------------------- scenario

def spec_problems(spec: dict) -> list:
    """Unknown keys (typos) and steps that don't say what to run: such a scenario is not run"""
    problems = [f"unknown scenario key {key!r}" for key in spec if key not in SCENARIO_KEYS]
    checks = [("check", check) for check in spec.get("checks", [])]
    for i, step in enumerate(spec.get("steps", []), 1):
        problems += [f"step {i}: unknown key {key!r}" for key in step if key not in STEP_KEYS]
        kinds = [kind for kind in STEP_KINDS if kind in step]
        if len(kinds) != 1:
            problems.append(f"step {i}: needs exactly one of {', '.join(STEP_KINDS)} (has {', '.join(kinds) or 'none'})")
        checks += [(f"step {i} check", check) for check in step.get("checks", [])]
    for label, check in checks:
        problems += [f"{label}: unknown key {key!r}" for key in check if key not in CHECK_KEYS]
        problems += [f"{label}: needs {key!r}" for key in ("sql", "expect") if key not in check]
    return problems


def step_title(step: dict) -> str:
    if step.get("name"):
        return step["name"]
    if "extractor" in step:
        return "extract-db-objects.py " + " ".join(step["extractor"])
    if "script" in step:
        return "python " + " ".join(step["script"])
    return ",".join(step.get("operations", []))


@dataclass
class RunContext:
    """One implementation running one scenario"""
    impl: str
    command_base: list
    debee_dir: Path
    workdir: Optional[Path]
    conn: dict
    db: str
    version: Optional[tuple]
    verbose: bool
    dry_run: bool


class Outcome:
    def __init__(self):
        self.lines = []  # (status, text)

    def add(self, status: str, text: str):
        self.lines.append((status, text))

    def count(self, status: str) -> int:
        return sum(1 for s, _ in self.lines if s == status)


def judge(outcome: Outcome, ok: bool, label: str, detail: str, known: dict, impl: str):
    issue = (known or {}).get(impl)
    if ok and issue:
        outcome.add("XPASS", f"{label} (known issue fixed? {issue})")
    elif ok:
        outcome.add("PASS", label)
    elif issue:
        outcome.add("XFAIL", f"{label} - known issue: {issue}")
    else:
        outcome.add("FAIL", f"{label}: {detail}")


def run_check(check: dict, context: RunContext, outcome: Outcome):
    if not version_applies(check, context.version):
        return
    env = {**clean_os_env(), **context.conn, "PGDATABASE": context.db}
    psql = context.conn.get("DBPSQLFILE", "psql")
    code, stdout, stderr = run([psql, "-X", "-w", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-c", check["sql"]], env=env)
    actual = stdout.strip()
    label = f"check {check.get('name') or check['sql']}"
    ok = code == 0 and actual == str(check["expect"])
    detail = f"expected {check['expect']!r}, got {actual!r}" + (f" ({stderr.strip()})" if stderr.strip() else "")
    judge(outcome, ok, label, detail, check.get("known_issue"), context.impl)


def json_object_key(record: dict) -> str:
    """'schema.name type' ('schema.table.trigger trigger', 'name schema') for a db-objects.json record"""
    if record["object_type"] == "schema":
        return f"{record['object_name']} schema"
    if record.get("table_name"):
        return f"{record['schema']}.{record['table_name']}.{record['object_name']} {record['object_type']}"
    return f"{record['schema']}.{record['object_name']} {record['object_type']}"


def json_object_problems(workdir: Path, spec: dict) -> list:
    """Compare a db-objects.json report with {"file", "count", "objects": {key: {field: value}}, "absent": [key]}"""
    path = workdir / spec.get("file", "db-objects.json")
    try:
        record_list = json.loads(path.read_text(encoding="utf-8"))
        keys = [json_object_key(r) for r in record_list]
    except (OSError, ValueError, KeyError, TypeError) as error:
        return [f"cannot read {path.name}: {error}"]
    records = dict(zip(keys, record_list))
    problems = [f"{path.name}: {key} twice" for key in sorted({key for key in keys if keys.count(key) > 1})]
    if "count" in spec and len(record_list) != spec["count"]:
        problems.append(f"{path.name}: {len(record_list)} objects, expected {spec['count']} ({', '.join(sorted(records))})")
    for key, fields in spec.get("objects", {}).items():
        record = records.get(key)
        if record is None:
            problems.append(f"{path.name}: no {key}")
            continue
        for field, expected in fields.items():
            if record.get(field) != expected:
                problems.append(f"{path.name}: {key} {field} = {record.get(field)!r}, expected {expected!r}")
    for key in spec.get("absent", []):
        if key in records:
            problems.append(f"{path.name}: unexpected {key}")
    return problems


def matching_paths(workdir: Path, pattern: str) -> list:
    """The existing paths for a file name; * and ? match within one path part"""
    if any(char in pattern for char in "*?["):
        return sorted(workdir.glob(pattern))
    path = workdir / pattern
    return [path] if path.exists() else []


def step_problems(step: dict, exit_code: int, output: str, workdir: Path) -> list:
    """Every expectation of a step its result doesn't meet"""
    problems = []
    expected_exit = step.get("expect_exit", 0)
    if expected_exit == "nonzero":
        if exit_code == 0:
            problems.append("exit 0, expected nonzero")
    elif exit_code != expected_exit:
        problems.append(f"exit {exit_code}, expected {expected_exit}")
    for key, value in step.get("expect_summary", {}).items():
        match = re.search(rf"^\s*(?:Error:\s*)?{re.escape(key)}:\s+(\d+)", output, re.MULTILINE)
        found = int(match.group(1)) if match else None
        if found != value:
            problems.append(f"{key} {found}, expected {value}")
    for text in step.get("expect_output", []):
        if text not in output:
            problems.append(f"output lacks {text!r}")
    for text in step.get("expect_no_output", []):
        if text in output:
            problems.append(f"output contains {text!r}")
    for file_name in step.get("expect_files", []):
        if not any(path.is_file() for path in matching_paths(workdir, file_name)):
            problems.append(f"file {file_name} not created")
    for file_name in step.get("expect_no_files", []):
        if matching_paths(workdir, file_name):
            problems.append(f"{file_name} exists")
    for file_name, text in step.get("expect_file_contains", {}).items():
        files = [path for path in matching_paths(workdir, file_name) if path.is_file()]
        if not files:
            problems.append(f"file {file_name} not created")
        elif not any(text in path.read_text(encoding="utf-8", errors="replace") for path in files):
            problems.append(f"{file_name} lacks {text!r}")
    if "expect_json_objects" in step:
        problems += json_object_problems(workdir, step["expect_json_objects"])
    return problems


def run_step(index: int, step: dict, context: RunContext, outcome: Outcome):
    label = f"step {index + 1} {step_title(step)}"
    if not version_applies(step, context.version):
        outcome.add("SKIP", f"{label} (not for this version)")
        return
    step = expand_placeholders(step, {"impl": context.impl, "debee_root": str(context.debee_dir.parent),
                                      "debee_version": ".".join(map(str, context.version)) if context.version else ""})
    command = build_command(context.impl, context.command_base, context.debee_dir, step)
    if context.dry_run:
        outcome.add("DRY", f"{label}: {subprocess.list2cmdline(command)}")
        return
    exit_code, stdout, error = run(command, merge_stderr=True, cwd=context.workdir,
                                   env={**clean_os_env(), "NO_COLOR": "1", **step.get("env", {})})
    if exit_code is None:
        outcome.add("FAIL", f"{label}: {error}")
        return
    output = ANSI.sub("", stdout)
    if context.verbose:
        print(f"{CYAN}--- {context.impl} {label} (exit {exit_code}) ---{NC}\n{output.rstrip()}")

    problems = step_problems(step, exit_code, output, context.workdir)
    if problems and not context.verbose:
        tail = "\n".join("      | " + line for line in output.rstrip().splitlines()[-15:])
        problems.append("last output lines:\n" + tail)
    judge(outcome, not problems, label, "; ".join(problems), step.get("known_issue"), context.impl)

    for check in step.get("checks", []):
        run_check(check, context, outcome)


def run_scenario(name: str, spec: dict, context: RunContext, src: Path, keep: bool) -> Outcome:
    """All steps and checks of one scenario for one implementation, in a fresh working copy"""
    outcome = Outcome()
    if not version_applies(spec, context.version):
        outcome.add("SKIP", "scenario not for this version")
        return outcome
    context.workdir = prepare_workdir(name, src, context.conn, context.db, context.debee_dir)
    try:
        for index, step in enumerate(spec.get("steps", [])):
            step = {**step, "env": {**spec.get("env", {}), **step.get("env", {})}}
            run_step(index, step, context, outcome)
        if not context.dry_run:
            for check in spec.get("checks", []):
                run_check(check, context, outcome)
    finally:
        if keep:
            outcome.add("INFO", f"working copy kept: {context.workdir}")
        else:
            shutil.rmtree(context.workdir, ignore_errors=True)
    return outcome


def report(title: str, outcome: Outcome, verbose: bool, totals: dict):
    """One block of the console report: the title with ok / FAIL, the lines that need attention"""
    head = f"{RED}FAIL{NC}" if outcome.count("FAIL") else f"{GREEN}ok{NC}"
    print(f"[{head}] {title}")
    for status, text in outcome.lines:
        color = {"PASS": GREEN, "FAIL": RED, "XFAIL": YELLOW, "XPASS": YELLOW}.get(status, CYAN)
        if status != "PASS" or verbose:
            print(f"    {color}{status:5}{NC} {text}")
    for status, _ in outcome.lines:
        totals[status] = totals.get(status, 0) + 1


# --------------------------------------------------------------------------- parity (no database)

def embedded_block(path: Path, first_line: str = HELPERS_FIRST_LINE, last_line_prefix: str = HELPERS_LAST_LINE_PREFIX):
    """Embedded code (the helper SQL by default), from its first to its last line (None if not found)"""
    lines = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
    if first_line not in lines:
        return None
    start = lines.index(first_line)
    end = next((i for i in range(start, len(lines)) if lines[i].startswith(last_line_prefix)), None)
    return None if end is None else "\n".join(lines[start:end + 1])


def first_difference(a: str, b: str, a_label: str, b_label: str) -> str:
    la, lb = a.split("\n"), b.split("\n")
    for n in range(max(len(la), len(lb))):
        x = la[n] if n < len(la) else "<missing>"
        y = lb[n] if n < len(lb) else "<missing>"
        if x != y:
            return f"line {n + 1}: {a_label} {x!r} vs {b_label} {y!r}"
    return "identical"


def llm_output(impl: str, base: list, debee_dir: Path):
    """(exit code, --llm text with trailing spaces and line endings normalised)"""
    if impl == "ps1":
        cmd = base + [f"& {ps_quote(debee_dir / 'debee.ps1')} -Llm; exit $LASTEXITCODE"]
    else:
        cmd = base + ["--llm"]
    code, stdout, stderr = run(cmd, merge_stderr=True, cwd=ROOT, env={**clean_os_env(), "NO_COLOR": "1"})
    text = ANSI.sub("", stdout or stderr).replace("\r\n", "\n")
    return code, "\n".join(line.rstrip() for line in text.strip("\n").split("\n"))


def run_parity(impls: dict, all_impls: dict, debee_dir: Path, outcome: Outcome):
    reference = embedded_block(debee_dir / SCRIPT_FILES["py"])
    if reference is None:
        outcome.add("SKIP", "no helper SQL in debee.py (debee < 1.2.0)")
    for impl in impls:
        if impl == "py" or reference is None:
            continue
        block = embedded_block(debee_dir / SCRIPT_FILES[impl])
        detail = "helper SQL not found" if block is None else first_difference(reference, block, "debee.py", SCRIPT_FILES[impl])
        judge(outcome, block == reference, f"helper SQL in {SCRIPT_FILES[impl]} equals debee.py", detail, None, impl)

    # updateDebee: debee.sh runs the same Python program as debee.py (debee.ps1 has its own)
    updater = embedded_block(debee_dir / SCRIPT_FILES["py"], UPDATER_FIRST_LINE, UPDATER_LAST_LINE_PREFIX)
    if updater is not None and "sh" in impls:
        block = embedded_block(debee_dir / SCRIPT_FILES["sh"], UPDATER_FIRST_LINE, UPDATER_LAST_LINE_PREFIX)
        detail = "updater not found" if block is None else first_difference(updater, block, "debee.py", "debee.sh")
        judge(outcome, block == updater, "updater in debee.sh equals debee.py", detail, None, "sh")

    # checkProject: all three run the same Python program (1.7.0+)
    checker = embedded_block(debee_dir / SCRIPT_FILES["py"], CHECK_FIRST_LINE, UPDATER_LAST_LINE_PREFIX)
    for impl in impls if checker is not None else []:
        if impl == "py":
            continue
        block = embedded_block(debee_dir / SCRIPT_FILES[impl], CHECK_FIRST_LINE, UPDATER_LAST_LINE_PREFIX)
        detail = "checkProject not found" if block is None else first_difference(checker, block, "debee.py", SCRIPT_FILES[impl])
        judge(outcome, block == checker, f"checkProject in {SCRIPT_FILES[impl]} equals debee.py", detail, None, impl)

    # investigate: all three run the same Python program (1.8.0+)
    investigator = embedded_block(debee_dir / SCRIPT_FILES["py"], INVESTIGATE_FIRST_LINE, UPDATER_LAST_LINE_PREFIX)
    for impl in impls if investigator is not None else []:
        if impl == "py":
            continue
        block = embedded_block(debee_dir / SCRIPT_FILES[impl], INVESTIGATE_FIRST_LINE, UPDATER_LAST_LINE_PREFIX)
        detail = "investigate not found" if block is None else first_difference(investigator, block, "debee.py", SCRIPT_FILES[impl])
        judge(outcome, block == investigator, f"investigate in {SCRIPT_FILES[impl]} equals debee.py", detail, None, impl)

    reference_code, llm_reference = llm_output("py", all_impls["py"], debee_dir)
    if reference_code != 0:
        outcome.add("FAIL", f"debee.py --llm: exit {reference_code}: {llm_reference[:200]}")
        return
    for impl, base in impls.items():
        if impl == "py":
            continue
        code, text = llm_output(impl, base, debee_dir)
        detail = f"exit {code}: {text[:200]}" if code != 0 else first_difference(llm_reference, text, "debee.py", SCRIPT_FILES[impl])
        judge(outcome, code == 0 and text == llm_reference, f"--llm of {SCRIPT_FILES[impl]} equals debee.py",
              detail, None, impl)


def scenario_dirs() -> dict:
    found = {PARITY: None, SMOKE: ROOT}
    for d in sorted(SCENARIOS_DIR.iterdir()):
        if (d / "scenario.json").is_file():
            found[d.name] = d
    return found


def prepare_workdir(name: str, src: Path, conn: dict, db: str, debee_dir: Path) -> Path:
    workdir = Path(tempfile.mkdtemp(prefix=f"debee-{name}-"))
    ignore = shutil.ignore_patterns(".debee.env", "scenario.json", "__pycache__", "db-objects.*", ".debee",
                                    *(ROOT_ONLY if src == ROOT else ()))
    shutil.copytree(src, workdir, ignore=ignore, dirs_exist_ok=True)
    if not (workdir / "00_recreate_database.sql").exists():
        shutil.copy2(ROOT / "00_recreate_database.sql", workdir)
    # prepareVersionTable expects the extractor and the dashboard template in the project folder
    if (debee_dir / EXTRACTOR_FILE).is_file():
        shutil.copy2(debee_dir / EXTRACTOR_FILE, workdir)
    if (debee_dir.parent / TEMPLATE_FILE).is_file():
        (workdir / TEMPLATE_FILE).parent.mkdir(exist_ok=True)
        shutil.copy2(debee_dir.parent / TEMPLATE_FILE, workdir / TEMPLATE_FILE)
    lines = [f"{k}={v}" for k, v in conn.items()] + [f"DBDESTDB={db}"]
    (workdir / ".debee.env").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return workdir


def drop_database(conn: dict, db: str):
    env = {**clean_os_env(), **conn, "PGDATABASE": conn.get("DBCONNECTDB", "postgres")}
    run([conn.get("DBPSQLFILE", "psql"), "-X", "-w", "-q", "-c", f'drop database if exists "{db}" with (force)'], env=env)


# --------------------------------------------------------------------------- main

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenarios", nargs="*", help="scenario names (default: all)")
    parser.add_argument("-i", "--impl", default="py,sh,ps1", help="comma-separated: py,sh,ps1 (default: all found)")
    parser.add_argument("-d", "--debee-dir", default=str(ROOT.parent / "debee" / "postgresql"),
                        help="folder with debee.py/.sh/.ps1 (default: ../debee/postgresql)")
    parser.add_argument("-l", "--list", action="store_true", help="list scenarios and exit")
    parser.add_argument("-v", "--verbose", action="store_true", help="print debee output of every step")
    parser.add_argument("--keep", action="store_true", help="keep temp working copies")
    parser.add_argument("--drop", action="store_true", help="drop the debee_check_* databases afterwards")
    parser.add_argument("--dry-run", action="store_true", help="print commands, run nothing")
    args = parser.parse_args()

    available = scenario_dirs()
    if args.list:
        for name, path in available.items():
            if path is None:
                print(f"{name:20} helper SQL, updater and --llm text identical in the scripts (no database)")
                continue
            spec = json.loads((path / "scenario.json").read_text(encoding="utf-8"))
            print(f"{name:20} {spec.get('description', '')}")
        return 0

    unknown = [s for s in args.scenarios if s not in available]
    if unknown:
        print(f"Unknown scenario(s): {', '.join(unknown)}. Use --list.", file=sys.stderr)
        return 2
    selected = {n: p for n, p in available.items() if not args.scenarios or n in args.scenarios}

    debee_dir = Path(args.debee_dir).resolve()
    if not (debee_dir / "debee.py").is_file():
        print(f"debee.py not found in {debee_dir}", file=sys.stderr)
        return 2

    all_impls = implementations(debee_dir)
    wanted = [i.strip() for i in args.impl.split(",") if i.strip()]
    impls = {i: all_impls[i] for i in wanted if i in all_impls}
    for i in wanted:
        if i not in all_impls:
            print(f"{YELLOW}Skipping {i}: interpreter not found{NC}")

    conn = connection_env()
    versions = {}
    for impl, base in impls.items():
        _, stdout, _ = run(version_cmd(impl, base, debee_dir), merge_stderr=True, cwd=ROOT, env=clean_os_env())
        versions[impl] = parse_version(stdout)
    print(f"debee: {debee_dir}")
    print("versions: " + ", ".join(f"{i} {'.'.join(map(str, v)) if v else '?'}" for i, v in versions.items()))
    server = f"{conn.get('PGHOST', 'localhost')}:{conn.get('PGPORT', '5432')} as {conn.get('PGUSER', '?')}"
    print(f"server: {server}\n", flush=True)
    if not args.dry_run and any(path is not None for path in selected.values()):
        env = {**clean_os_env(), **conn, "PGDATABASE": conn.get("DBCONNECTDB", "postgres")}
        code, stdout, stderr = run([conn.get("DBPSQLFILE", "psql"), "-X", "-w", "-A", "-t", "-c", "select 1"],
                                   merge_stderr=True, env=env)
        if code != 0:
            print(f"{RED}Cannot connect to {server}; set the connection in .debee.env{NC}\n{(stdout or stderr).strip()}",
                  file=sys.stderr)
            return 2

    totals = {}
    for name, src in selected.items():
        if src is None:
            outcome = Outcome()
            if not args.dry_run:
                run_parity(impls, all_impls, debee_dir, outcome)
            report(name, outcome, args.verbose, totals)
            continue
        spec = json.loads((src / "scenario.json").read_text(encoding="utf-8"))
        problems = spec_problems(spec)
        if problems:
            outcome = Outcome()
            for problem in problems:
                outcome.add("FAIL", problem)
            report(f"{name}: scenario.json", outcome, args.verbose, totals)
            continue
        db = "debee_check_" + re.sub(r"[^a-z0-9]+", "_", name.lower())
        for impl, base in impls.items():
            context = RunContext(impl, base, debee_dir, None, conn, db, versions[impl], args.verbose, args.dry_run)
            report(f"{name} / {impl}", run_scenario(name, spec, context, src, args.keep), args.verbose, totals)
        if args.drop and not args.dry_run:
            drop_database(conn, db)

    print("\n" + "  ".join(f"{k}: {v}" for k, v in sorted(totals.items())))
    return 1 if totals.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
