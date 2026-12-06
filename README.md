# debee-database

Test project for [debee](../debee). It plays the same role for debee that `db-gen-database` plays for
db-gen: a real debee project to try features on during development, plus a scenario harness that runs
**all three implementations** (`debee.py`, `debee.sh`, `debee.ps1`) and checks they behave the same.

debee is used straight from `../debee/postgresql` (not copied), so a change is tested as soon as it is saved.

## Setup

1. A reachable PostgreSQL 13+ server and `psql` 15+ on PATH (`00_recreate_database.sql` uses `\getenv`).
2. Connection: `debee.env` has `localhost:5432` / `postgres`. Put your own values (and `PGPASSWORD`)
   in `.debee.env`, which is gitignored:
   ```
   PGHOST=localhost
   PGPORT=5417
   PGUSER=postgres
   PGPASSWORD=...
   ```
3. Python 3.8+ for `check.py`; bash (Git Bash on Windows) and `pwsh` / `powershell` for the other two
   implementations. Missing interpreters are skipped.

## Two ways to use it

### Playground (this folder)

A small debee project with database `debee_test`: a pre-update script, three migrations, a post-update
script and a `tests/` folder (one flat test, one transaction suite). Every file debee runs writes to
`probe.run_log`, so you can see what ran and in which order.

```
make setup                # fullService
make test                 # runTests -> PASSED: 3, FAILED: 0
make test IMPL=ps1        # the same with debee.ps1 (IMPL=py|sh|ps1)
make sql                  # psql into debee_test
```

### Scenario checks

```
make check                          # every scenario x every implementation
make check SCENARIO=migration-range
make check-ps1                      # one implementation
python check.py --list
python check.py -v runtests-reporting -i py   # -v prints debee's output of every step
python check.py --dry-run                     # only print the commands
python check.py --keep --drop                 # keep temp copies / drop the debee_check_* databases afterwards
```

For each scenario and implementation, `check.py`:
1. copies the scenario folder to a temp dir (plus the shared `00_recreate_database.sql` if it has none),
2. writes a `.debee.env` with the connection from this folder's `debee.env` + `.debee.env` and
   `DBDESTDB=debee_check_<scenario>`, so scenarios never touch `debee_test` or each other,
3. runs the steps with that implementation's CLI syntax, then runs the SQL checks with `psql`.

Results: `PASS`, `FAIL`, `XFAIL` (fails as expected because of a recorded known issue), `XPASS` (a known
issue no longer fails: remove the `known_issue` entry), `SKIP` (step not for this debee version).
The exit code is 1 when anything `FAIL`s.

| Scenario | Covers |
|---|---|
| `smoke` | this project: `fullService`, then `runTests` green |
| `migration-naming` | only `NNN_*.sql` runs; `.md`, letters, 2 / 4 digits, `-` separator are skipped; `000` and `999` run |
| `migration-range` | CLI `-s/-n`, fallback to `DBUPDATESTARTNUMBER` / `DBUPDATEENDNUMBER`, CLI wins |
| `migration-error` | a migration with an SQL error fails `updateDatabase` and stops the rest |
| `pre-post-scripts` | `fullService` order; `;`-separated scripts; a missing script only warns |
| `exec-sql` | `execSql` with inline SQL and with a file |
| `prod-guard` | `DBPRODENVIRONMENT=true`: no `-y` aborts, `-y` runs |
| `runtests-reporting` | result counting: flat files, suite failure in the middle, tokens inside words, `SKIP`, filter; separate expectations for <= 1.1.x and 1.2.0 |
| `runtests-helpers` | 1.2.0 `pg_temp` helpers: every assertion positive and negative, `ctx_*` across files, `skip`, CONTEXT lines not counted |
| `runtests-failure-modes` | 1.2.0 `SETUP FAILED`, `continue_on_failure: false`, isolation `none` continues, cleanup after a failed setup |
| `runtests-defaults` | 1.2.0 `tests.json` defaults (isolation, `search_path`, shared setup) for suites and flat files, `inherit_setup`, `helpers: false`, unknown-key warning |
| `runtests-filter` | 1.3.0 test filter: substring, glob, exact name, comma list, `@groups` (nested, negated), `suite/file`, `!` exclusions; unknown group / cycle / no match exit 1 |
| `runtests-unicode` | 1.5.2 a failure message with characters outside the console code page (Czech) is printed, not a crash |
| `runtests-known-issue` | 1.6.0 `pg_temp.known_issue`: a failing check is a `KNOWN ISSUE` (own summary line, run passes), a passing one a `FAIL`; in suites, DO blocks and flat files; the `ctx_get` hint for `suite/file` filters |
| `psql-variables` | 1.6.0 `DBDESTDB`, `DBENVIRONMENT` and `DBPSQLVARS` settings as psql variables in migrations, post-update scripts, `execSql` and tests; passwords, bad names and missing settings skipped with a warning |
| `default-operations` | 1.6.0 `DBOPERATIONS` runs without `-o`; `-o` wins |
| `env-values` | 1.7.0 env file values parsed alike: backslashes, `=` in a value, matching quotes, apostrophes, padding, CRLF; they reach psql unchanged |
| `check-project` | 1.7.0 `checkProject`: every env file finding in a real git repository (committed password, committed local file, untracked env file, unknown key, missing script, bad `DBOPERATIONS`, prod + recreate, start number), migrations that never run, gaps, stale `db-objects.json`, tests.json groups, transaction-isolation statements; `-e` narrows; no prod prompt; `--online` |
| `env-base` | 1.6.0 `DEBEEBASEENV` chains (root first, later wins, empty value clears, local files of bases not read), loop and missing base stop the run; `--print-env` / `--export-env` |
| `version-table` | 1.4.0 `prepareVersionTable` / `extract-db-objects.py`: statement parser (BOM, comments, function bodies vs `DO` blocks, `search_path`, quoted names, overloads, ad-hoc), all four formats with their content, cache, `--list` / `--show` / `--diff`; 1.5.0 the warnings of every format |
| `version-table-scripts` | 1.7.0 the extractor indexes the pre/post-update scripts the env file names (any name / folder, run order); unnamed `9N_` files not indexed; a named script in `DBADHOCDIRECTORY` is not also ad-hoc |
| `version-markers` | 1.4.0 `start_version_update` / `stop_version_update` as versions: spanning files, components, missing stop; `vX` points for `--show` / `--diff`, `--versions`, `--changes` |
| `object-links` | 1.4.0 history across renames (`RENAME TO`, `SET SCHEMA`, schema rename, triggers follow their table) and `-- debee:` directives (`continues`, `continued-by`, `replaces`, `replaced-by`, `ignore`); 1.5.0 argument types as Postgres names them (arrays, `timestamp`, `float`), procedure OUT arguments in directives, a directive at the end of a `DO` body, `--diff --to` alone |
| `self-update` | 1.5.0 `updateDebee` from a local release folder: install, nothing to do, CRLF checkouts, `DEBEEFEATURES` / `DEBEESCRIPTS` (add, remove, `VERSIONTABLE:off` stops `prepareVersionTable`), abort, undo of a failed update, a file changed locally and `--force` (timestamped backup), `--to-version` (a real downgrade, `v` prefix, a release without `debee.json`), a bad release description, checksum mismatch, the daily update check and its cache |
| `parity` | no database: the embedded helper SQL and the `--llm` text are identical in all three scripts, the updater in `debee.sh` equals `debee.py` |

## Adding a scenario

Create `scenarios/<name>/` with a `debee.env` (scenario settings only; the connection and `DBDESTDB`
come from the harness), the files debee should see, and a `scenario.json`:

```json
{
  "description": "One line, shown by --list",
  "since": "1.2.0",
  "steps": [
    { "operations": ["recreateDatabase"] },
    {
      "name": "optional label",
      "operations": ["updateDatabase"],
      "start": 2, "end": 4,
      "test_filter": "name", "test_verbose": false,
      "sql": "select 1", "sql_file": "script.sql",
      "extractor": ["--list", "auth.get_user"],
      "script": ["{debee_root}/.github/scripts/package-release.py", "{debee_version}", "releases", "--latest"],
      "to_version": "1.5.0", "force": true,
      "environment": "gcp", "print_env": true, "export_env": true, "online": true,
      "env": { "DBDIFFTOOL": "" },
      "yes": true,
      "since": "1.2.0", "until": "1.1.99",
      "expect_exit": 0,
      "expect_summary": { "PASSED": 3, "FAILED": 0 },
      "expect_output": ["text"], "expect_no_output": ["text"],
      "expect_files": ["db-objects.json"], "expect_no_files": ["debee/ai"],
      "expect_file_contains": { "debee/manifest.json": "\"version\": \"9.9.0\"" },
      "expect_json_objects": { "count": 3, "objects": { "auth.get_user function": { "total_updates": 2 } }, "absent": ["public.if table"] },
      "known_issue": { "py": "why it fails today" },
      "checks": [{ "sql": "select ...", "expect": "value" }]
    }
  ],
  "checks": [
    { "name": "label", "sql": "select string_agg(step, ',' order by id) from probe.run_log", "expect": "001,002" }
  ]
}
```

- A step runs exactly one of `operations` (the orchestrator), `extractor` or `script`; every other key is
  optional. `expect_exit` defaults to `0` and also accepts `"nonzero"`; `yes` defaults to `true` (passes
  `-y` / `-Yes`). A check needs `sql` and `expect` and may have `name`, `since` / `until` and `known_issue`.
- Unknown keys (a typo like `expect_ouput`) fail the scenario before it runs, so an expectation can't be
  skipped silently.
- `since` / `until` (on a scenario, step or check) limit it to a range of debee versions, so the
  expectations for a new feature can be written before it is released.
- Step-level `checks` run right after that step; top-level `checks` after all steps.
- `extractor` runs `extract-db-objects.py` with those arguments instead of an orchestrator (the same for every
  implementation). Every working copy gets `extract-db-objects.py` and `debee/version_table_template.html` from the
  debee repo, as `prepareVersionTable` expects them in the project folder.
- `script` runs Python with those arguments in the working copy instead of an orchestrator, e.g. to build a
  release folder or change a file between steps.
- `to_version` / `force` pass `--to-version` / `--force` (`-ToVersion` / `-Force`) for `updateDebee`.
- `environment` passes `-e` / `-Environment`; `print_env` / `export_env` pass `--print-env` / `--export-env`
  (`-PrintEnv` / `-ExportEnv`). The harness writes the connection only into `.debee.env`, so a step with
  `environment` has none unless the scenario's own files give it (fine for `print_env`).
- Placeholders in any string of a step: `{impl}` = the implementation (`py`, `sh`, `ps1`), so `debee.{impl}`
  is the running script; `{debee_root}` = the debee repo; `{debee_version}` = the version of the script
  under test (`-V`).
- File names in `expect_files`, `expect_no_files` and `expect_file_contains` may hold `*` / `?` (one path part,
  e.g. `.debee/backup/9.9.0-*/debee.ps1`); `expect_file_contains` maps a file to text it must contain (in at
  least one of the matching files).
- `env` adds environment variables to the step; a top-level `env` applies to every step (a step's own wins).
  `PG*`, `DB*` and `DEBEE*` variables and `CI` of your own shell never reach a step, and
  `DEBEEUPDATECHECK=false` is set so no step asks GitHub for a new release (a step can turn it on). The env
  files of the scenario win over `env`, as debee loads them on top of the environment.
- `expect_json_objects` checks a `db-objects.json` report (`file` to use another name): `count` (records in
  the file), `objects` keyed `schema.name type` (`name schema` for schemas, `schema.table.trigger trigger` for
  triggers) with the expected fields, and `absent` keys. A key that appears twice is a failure.
- Step output is stdout and stderr together; a `checks` query compares psql's stdout only (its stderr is
  shown when it fails).
- Every file debee runs should call `select probe.log('<id>');`. The recreate script creates
  `probe.run_log` and `probe.log()`.

## Known issues

None open. The five bugs this project found in debee 1.1.2 (migration SQL errors ignored, production
guard bypassed in ps1, ps1 exit code and summary counts, non-`.sql` migrations in py/sh, sh counting
differently) are fixed in 1.2.0. Add new ones as `known_issue` entries until they are fixed.

Local note: with Docker on Windows, use `PGHOST=127.0.0.1` in `.debee.env`. With `localhost`, psql's
`\connect` in `00_recreate_database.sql` tries IPv6 `::1` first and fails.
