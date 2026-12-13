#!/usr/bin/env python3
"""Retail360 pipeline: load new files into RAW, then dbt build, then review the results.

Requirements 7.2 (dbt build from the command line after each load) and 7.3 (review test results
before publishing the marts).

Steps
  1. CALL RETAIL360.RAW.SP_LOAD_RAW_FILES() through the snow CLI; stop if any file FAILED.
  2. dbt build (models + tests + snapshots + unit tests). Never --full-refresh.
       default: two passes
         pass 1  staging + intermediate (and their tests)
         pass 2  everything else (marts, snapshots, custom tests), only if pass 1 is clean
       --single-pass: one plain dbt build of the whole project.
  3. Read target/run_results.json after each pass and print a summary table.
  4. Exit code (0 ok, 1 dbt failure/skipped, 2 load failed, 3 tool problem, 4 bad usage).
  5. Log to logs/pipeline_YYYYMMDD_HHMMSS.log (git-ignored).

No credentials live here: Snowflake access comes from the snow CLI connection, dbt reads the user's
own profile. Account hosts and URLs are redacted from console and log.
Standard library only.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DBT_DIR = REPO / "dbt_retail360"
LOG_DIR = REPO / "logs"
CONNECTION = "retail360"
LOAD_SQL = "CALL RETAIL360.RAW.SP_LOAD_RAW_FILES()"

# Pass 1 = these paths. Pass 2 = everything except these paths. Path selectors (not graph selectors)
# so that the two passes together equal one full build: no node missing, none run twice.
PASS1_PATHS = ["path:models/staging", "path:models/intermediate"]
# "cautious" selects a test only when ALL its parents are selected. Without it a test that reads a mart AND a
# staging table (e.g. a row-count reconciliation) is pulled into pass 1 and runs against the OLD marts, so a real
# refresh makes it fail for the wrong reason. With it, such a test waits for pass 2 (after the marts are rebuilt).
INDIRECT = ["--indirect-selection", "cautious"]
MART_LAYERS = {"marts", "snapshots"}


def tests_reading_marts(manifest, test_ids):
    """Return the ids from test_ids whose direct dependencies include a model under models/marts or a snapshot.
    manifest is dbt's parsed manifest.json (a dict). Used by the unit tests to prove pass 1 holds no such test."""
    nodes = manifest.get("nodes", {})
    tests = {**nodes, **manifest.get("unit_tests", {})}
    found = []
    for tid in test_ids:
        t = tests.get(tid)
        if t is None:
            continue
        for dep in t.get("depends_on", {}).get("nodes", []):
            d = nodes.get(dep)
            if not d:
                continue
            first = str(d.get("original_file_path", "")).replace("\\", "/").split("/")
            in_marts = len(first) > 1 and first[0] == "models" and first[1] == "marts"
            if d.get("resource_type") == "snapshot" or in_marts:
                found.append(tid)
                break
    return found

EXIT_OK, EXIT_DBT, EXIT_LOAD, EXIT_TOOL, EXIT_USAGE = 0, 1, 2, 3, 4

OK_STATUSES = {"success", "pass"}
# dbt reports these for things it does not execute (e.g. the dashboard exposure); they are not failures.
IGNORED_STATUSES = {"no-op", "reused"}
IGNORED_TYPES = {"exposure", "source"}
TYPES = ["model", "snapshot", "test", "unit_test"]

_REDACT = [
    re.compile(r"https?://\S+", re.I),
    re.compile(r"[\w.\-]*snowflakecomputing\.(?:com|cn)\S*", re.I),
    re.compile(r"[\w.\-]*privatelink\.snowflake\S*", re.I),
    re.compile(r"[\w.\-]*\.snowflake\.app\S*", re.I),
]


def redact(text):
    """Replace account hosts and URLs with a placeholder."""
    for rx in _REDACT:
        text = rx.sub("<redacted-url>", text)
    return text


class Logger:
    def __init__(self, path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(path, "a", encoding="utf-8")

    def line(self, text=""):
        for part in str(text).splitlines() or [""]:
            part = redact(part)
            print(part, flush=True)
            self.fh.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {part}\n")
            self.fh.flush()

    def close(self):
        self.fh.close()


# ---------------------------------------------------------------- pure functions (unit tested)

_LOAD_RX = re.compile(
    r"files=(\d+)\s+loaded=(\d+)\s+failed=(\d+)\s+skipped=(\d+)\s+rows_loaded=(\d+)")


def parse_load_summary(text):
    """Parse the one-line result of SP_LOAD_RAW_FILES. Returns a dict or None if unrecognised."""
    if not text:
        return None
    if "no new files" in text:
        return {"files": 0, "loaded": 0, "failed": 0, "skipped": 0, "rows_loaded": 0}
    m = _LOAD_RX.search(text)
    if not m:
        return None
    keys = ["files", "loaded", "failed", "skipped", "rows_loaded"]
    return dict(zip(keys, map(int, m.groups())))


def node_type(unique_id):
    return unique_id.split(".", 1)[0]


def summarize_results(results):
    """results: list of dicts with unique_id, status, message. Returns (counts, problems)."""
    counts = {}
    problems = []
    for r in results:
        t = node_type(r["unique_id"])
        status = str(r.get("status", "")).lower()
        if t in IGNORED_TYPES or status in IGNORED_STATUSES:
            continue
        bucket = "ok" if status in OK_STATUSES else status
        if bucket not in ("ok", "warn", "fail", "error", "skipped"):
            bucket = "error"
        counts.setdefault(t, dict.fromkeys(("ok", "warn", "fail", "error", "skipped"), 0))
        counts[t][bucket] += 1
        if bucket in ("fail", "error", "skipped", "warn"):
            problems.append((bucket, r["unique_id"], (r.get("message") or "").strip()))
    return counts, problems


def load_run_results(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        {"unique_id": r["unique_id"], "status": r.get("status"), "message": r.get("message")}
        for r in data.get("results", [])
    ]


def format_table(counts):
    head = f"{'type':<12}{'pass/ok':>9}{'warn':>7}{'fail':>7}{'error':>7}{'skipped':>9}{'total':>8}"
    lines = [head, "-" * len(head)]
    tot = dict.fromkeys(("ok", "warn", "fail", "error", "skipped"), 0)
    for t in TYPES + sorted(set(counts) - set(TYPES)):
        if t not in counts:
            continue
        c = counts[t]
        for k in tot:
            tot[k] += c[k]
        lines.append(f"{t:<12}{c['ok']:>9}{c['warn']:>7}{c['fail']:>7}{c['error']:>7}"
                     f"{c['skipped']:>9}{sum(c.values()):>8}")
    lines.append("-" * len(head))
    lines.append(f"{'ALL':<12}{tot['ok']:>9}{tot['warn']:>7}{tot['fail']:>7}{tot['error']:>7}"
                 f"{tot['skipped']:>9}{sum(tot.values()):>8}")
    return "\n".join(lines)


def exit_code_for(counts, strict_warn=False):
    bad = sum(c["fail"] + c["error"] + c["skipped"] + (c["warn"] if strict_warn else 0)
              for c in counts.values())
    return EXIT_DBT if bad else EXIT_OK


def marts_built_but_failed(results, problems):
    """True when a mart model was built (success) in a run that also has failed/errored nodes."""
    built = any(r["unique_id"].startswith("model.") and ".marts." in r["unique_id"]
                or (r["unique_id"].startswith("model.") and re.search(r"\.(dim|fct)_", r["unique_id"]))
                for r in results if str(r.get("status")).lower() == "success")
    failed = any(b in ("fail", "error") for b, _, _ in problems)
    return built and failed


def report_results(results, log, strict_warn=False, title="dbt results"):
    counts, problems = summarize_results(results)
    log.line(f"=== {title} ===")
    for ln in format_table(counts).splitlines():
        log.line(ln)
    for bucket, uid, msg in problems:
        log.line(f"  {bucket.upper():<8}{uid}" + (f"  -- {msg[:200]}" if msg else ""))
    if marts_built_but_failed(results, problems):
        log.line("!!! MARTS ARE BUILT BUT SOME TESTS FAILED: do not use the dashboard until reviewed !!!")
    return counts, exit_code_for(counts, strict_warn)


# ---------------------------------------------------------------- tool calls

def find_dbt():
    exe = Path(sys.executable).parent / ("dbt.exe" if sys.platform == "win32" else "dbt")
    if exe.exists():
        return str(exe)
    return shutil.which("dbt")


def run_load(log):
    snow = shutil.which("snow")
    if not snow:
        log.line("ERROR: snow CLI not found on PATH")
        return None
    cmd = [snow, "sql", "-c", CONNECTION, "-q", LOAD_SQL, "--format", "json"]
    log.line(f"> snow sql -c {CONNECTION} -q \"{LOAD_SQL}\"")
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        log.line(f"ERROR: snow exited with {p.returncode}")
        log.line((p.stderr or "")[-1500:])
        log.line((p.stdout or "")[-1500:])
        return None
    try:
        rows = json.loads(p.stdout)
        text = str(next(iter(rows[0].values())))
    except (ValueError, IndexError, StopIteration, AttributeError):
        log.line("ERROR: could not read the procedure result")
        return None
    log.line(f"procedure result: {text}")
    return parse_load_summary(text)


def run_dbt_pass(dbt, args, log):
    """Run one dbt build; return (list of results, dbt exit code) or (None, code) if no results file."""
    rr = DBT_DIR / "target" / "run_results.json"
    if rr.exists():
        rr.unlink()  # so a stale file from an earlier run can never be read as this run's result
    cmd = [dbt, "build", "--project-dir", str(DBT_DIR)] + args
    log.line("> dbt build " + " ".join(args))
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", cwd=str(REPO))
    for ln in p.stdout:
        log.line(ln.rstrip())
    code = p.wait()
    if not rr.exists():
        return None, code
    return load_run_results(rr), code


# ---------------------------------------------------------------- main

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        print(f"usage error: {message}", file=sys.stderr)
        sys.exit(EXIT_USAGE)


def build_parser():
    ap = _Parser(description="Load new files, dbt build, review results. --full-refresh is not supported.")
    ap.add_argument("--skip-load", action="store_true", help="skip step 1 (the load procedure)")
    ap.add_argument("--select", nargs="+", metavar="SEL", help="one dbt build with this selection")
    ap.add_argument("--single-pass", action="store_true", help="one plain dbt build of everything")
    ap.add_argument("--allow-failed-load", action="store_true", help="continue even if a file FAILED")
    ap.add_argument("--strict-warn", action="store_true", help="treat dbt warnings as failures")
    ap.add_argument("--summarize-only", metavar="FILE",
                    help="read a run_results.json, print the summary, set the exit code, run nothing else")
    return ap


def main(argv=None):
    ap = build_parser()
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        ap.error("unsupported arguments: " + " ".join(unknown)
                 + (" (--full-refresh is never allowed)" if any("full-refresh" in u for u in unknown) else ""))
    log = Logger(LOG_DIR / f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
    try:
        return _run(args, log)
    finally:
        log.line(f"log file: logs/{log.path.name}")
        log.close()


def _run(args, log):
    if args.summarize_only:
        try:
            results = load_run_results(args.summarize_only)
        except (OSError, ValueError, KeyError) as e:
            log.line(f"ERROR: cannot read results file: {e}")
            return EXIT_TOOL
        _, code = report_results(results, log, args.strict_warn, "summary of " + Path(args.summarize_only).name)
        log.line(f"exit code {code}")
        return code

    log.line("Retail360 pipeline started")
    if args.skip_load:
        log.line("step 1 skipped (--skip-load)")
    else:
        log.line("step 1: load new files into RAW")
        summary = run_load(log)
        if summary is None:
            log.line("exit code 3 (load step could not run or its result was not understood)")
            return EXIT_TOOL
        if summary["failed"] > 0 and not args.allow_failed_load:
            log.line(f"STOP: {summary['failed']} file(s) FAILED to load. See RAW.AUDIT_LOG. "
                     "Fix the file, or re-run with --allow-failed-load. exit code 2")
            return EXIT_LOAD
        log.line(f"load ok: {summary}")

    dbt = find_dbt()
    if not dbt:
        log.line("ERROR: dbt not found (use the project .venv python). exit code 3")
        return EXIT_TOOL

    if args.select:
        passes = [("selection", ["--select"] + args.select)]
    elif args.single_pass:
        passes = [("single pass", [])]
    else:
        passes = [("pass 1: staging + intermediate", ["--select"] + PASS1_PATHS + INDIRECT),
                  ("pass 2: marts, snapshots, tests that read marts", ["--exclude"] + PASS1_PATHS + INDIRECT)]

    final = EXIT_OK
    seen = {}
    total = {}
    for i, (name, a) in enumerate(passes, 1):
        log.line(f"step 2: dbt build, {name}")
        results, dcode = run_dbt_pass(dbt, a, log)
        if results is None:
            log.line(f"ERROR: dbt produced no run_results.json (dbt exit {dcode}). exit code 3")
            return EXIT_TOOL
        counts, code = report_results(results, log, args.strict_warn, name)
        for r in results:
            if node_type(r["unique_id"]) in IGNORED_TYPES or str(r.get("status")).lower() in IGNORED_STATUSES:
                continue
            seen[r["unique_id"]] = seen.get(r["unique_id"], 0) + 1
        for t, c in counts.items():
            tot = total.setdefault(t, dict.fromkeys(c, 0))
            for k, v in c.items():
                tot[k] += v
        if dcode != 0 and code == EXIT_OK:
            code = EXIT_DBT  # dbt itself said failure even though every node looks fine
        if code != EXIT_OK:
            final = code
            if i < len(passes):
                log.line("STOP: pass failed, the next pass is NOT run (marts and snapshots are untouched)")
            break
    twice = sorted(u for u, n in seen.items() if n > 1)
    if len(passes) > 1:
        log.line(f"nodes executed: {len(seen)}; executed more than once: {len(twice)}")
        for u in twice:
            log.line(f"  RAN TWICE {u}")
        if twice:
            final = final or EXIT_DBT
        log.line("=== combined ===")
        for ln in format_table(total).splitlines():
            log.line(ln)
    log.line(f"pipeline finished, exit code {final}")
    return final


if __name__ == "__main__":
    sys.exit(main())
