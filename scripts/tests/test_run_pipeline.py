"""Unit tests for scripts/run_pipeline.py (no Snowflake, no dbt needed). Run:
   python -m unittest discover -s scripts/tests -v
"""
import io
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import run_pipeline as rp  # noqa: E402

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "run_results_with_failure.json"


class LoadSummary(unittest.TestCase):
    def test_no_new_files(self):
        s = rp.parse_load_summary("run abc: no new files; nothing loaded")
        self.assertEqual(s["failed"], 0)
        self.assertEqual(s["files"], 0)

    def test_loaded(self):
        s = rp.parse_load_summary("run abc: files=5 loaded=5 failed=0 skipped=0 rows_loaded=1000")
        self.assertEqual((s["files"], s["loaded"], s["failed"], s["rows_loaded"]), (5, 5, 0, 1000))

    def test_failed_file_is_visible(self):
        s = rp.parse_load_summary("run abc: files=5 loaded=4 failed=1 skipped=0 rows_loaded=900")
        self.assertEqual(s["failed"], 1)

    def test_unrecognised_text(self):
        self.assertIsNone(rp.parse_load_summary("something else"))
        self.assertIsNone(rp.parse_load_summary(""))
        self.assertIsNone(rp.parse_load_summary(None))


class Results(unittest.TestCase):
    def setUp(self):
        self.results = rp.load_run_results(FIXTURE)

    def test_counts(self):
        counts, problems = rp.summarize_results(self.results)
        self.assertEqual(counts["test"], {"ok": 1, "warn": 1, "fail": 1, "error": 0, "skipped": 0})
        self.assertEqual(counts["model"]["skipped"], 1)
        self.assertEqual(counts["snapshot"]["skipped"], 1)
        self.assertEqual(counts["unit_test"]["ok"], 1)
        kinds = sorted(b for b, _, _ in problems)
        self.assertEqual(kinds, ["fail", "skipped", "skipped", "warn"])

    def test_failure_gives_nonzero_exit(self):
        counts, _ = rp.summarize_results(self.results)
        self.assertEqual(rp.exit_code_for(counts), rp.EXIT_DBT)

    def test_warn_only_is_ok_unless_strict(self):
        only_warn = [r for r in self.results if r["status"] == "warn"]
        counts, _ = rp.summarize_results(only_warn)
        self.assertEqual(rp.exit_code_for(counts), rp.EXIT_OK)
        self.assertEqual(rp.exit_code_for(counts, strict_warn=True), rp.EXIT_DBT)

    def test_all_green_is_zero(self):
        green = [{"unique_id": "model.x.a", "status": "success"}, {"unique_id": "test.x.b", "status": "pass"}]
        counts, _ = rp.summarize_results(green)
        self.assertEqual(rp.exit_code_for(counts), rp.EXIT_OK)

    def test_exposure_noop_is_not_an_error(self):
        res = [{"unique_id": "model.x.a", "status": "success"},
               {"unique_id": "exposure.retail360.retail360_dashboard", "status": "no-op", "message": "NO-OP"},
               {"unique_id": "model.x.b", "status": "reused"}]
        counts, problems = rp.summarize_results(res)
        self.assertEqual(problems, [])
        self.assertNotIn("exposure", counts)
        self.assertEqual(rp.exit_code_for(counts), rp.EXIT_OK)

    def test_marts_built_but_failed_banner(self):
        res = [{"unique_id": "model.retail360.dim_customers", "status": "success"},
               {"unique_id": "test.retail360.t", "status": "fail"}]
        _, problems = rp.summarize_results(res)
        self.assertTrue(rp.marts_built_but_failed(res, problems))
        _, problems = rp.summarize_results(self.results)
        self.assertFalse(rp.marts_built_but_failed(self.results, problems))  # fct_orders was skipped, not built

    def test_summarize_only_exit_code(self):
        self.assertEqual(rp.main(["--summarize-only", str(FIXTURE)]), rp.EXIT_DBT)


class Redaction(unittest.TestCase):
    def test_account_host(self):
        t = "250001: Could not connect to Snowflake backend after 0 attempt(s) at myorg-myacct.snowflakecomputing.com:443"
        out = rp.redact(t)
        self.assertNotIn("snowflakecomputing", out)
        self.assertNotIn("myorg", out)

    def test_url_and_variants(self):
        for t in ["see https://app.snowflake.com/org/acct/#/x for details",
                  "host xy12345.eu-west-1.snowflakecomputing.com failed",
                  "abc.privatelink.snowflakecomputing.com",
                  "https://example.org/path?q=1"]:
            out = rp.redact(t)
            self.assertIn("<redacted-url>", out, t)
            self.assertNotRegex(out, r"snowflakecomputing|https?://", t)

    def test_plain_text_untouched(self):
        t = "dbt build: 276 nodes, 0 errors"
        self.assertEqual(rp.redact(t), t)

    def test_logger_redacts_console_and_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            log = rp.Logger(Path(d) / "x.log")
            buf = io.StringIO()
            old, sys.stdout = sys.stdout, buf
            try:
                log.line("connect to acct-1.snowflakecomputing.com failed")
            finally:
                sys.stdout = old
            log.close()
            self.assertNotIn("snowflakecomputing", buf.getvalue())
            self.assertNotIn("snowflakecomputing", (Path(d) / "x.log").read_text())


class Usage(unittest.TestCase):
    def test_full_refresh_refused(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            rp.main(["--full-refresh"])
        self.assertEqual(cm.exception.code, rp.EXIT_USAGE)

    def test_pass_selectors_are_complementary(self):
        # pass 1 selects the paths; pass 2 excludes the same list
        self.assertEqual(rp.PASS1_PATHS, ["path:models/staging", "path:models/intermediate"])
        self.assertEqual(rp.INDIRECT, ["--indirect-selection", "cautious"])


def _fake_manifest():
    """Tiny manifest: two staging/intermediate models, one mart, one snapshot and five tests."""
    def model(path):
        return {"resource_type": "model", "original_file_path": path, "depends_on": {"nodes": []}}
    def test(*deps):
        return {"resource_type": "test", "original_file_path": "tests/x.sql", "depends_on": {"nodes": list(deps)}}
    return {"nodes": {
        "model.p.stg_a": model("models/staging/stg_a.sql"),
        "model.p.int_a": model("models/intermediate/int_a.sql"),
        "model.p.fct_a": model("models/marts/fct_a.sql"),
        "snapshot.p.snap_a": {"resource_type": "snapshot", "original_file_path": "snapshots/_s.yml", "depends_on": {"nodes": []}},
        "test.p.only_stg": test("model.p.stg_a"),
        "test.p.stg_and_int": test("model.p.stg_a", "model.p.int_a"),
        "test.p.reads_mart": test("model.p.stg_a", "model.p.fct_a"),
        "test.p.reads_snapshot": test("model.p.int_a", "snapshot.p.snap_a"),
        "test.p.mart_only": test("model.p.fct_a"),
    }, "unit_tests": {"unit_test.p.u": {"resource_type": "unit_test", "depends_on": {"nodes": ["model.p.stg_a"]}}}}


class MartReadingTests(unittest.TestCase):
    """Offline: the detector itself must be able to fail, so it is checked on a fake manifest."""

    def test_detects_tests_that_read_a_mart_or_snapshot(self):
        m = _fake_manifest()
        ids = ["test.p.only_stg", "test.p.stg_and_int", "test.p.reads_mart", "test.p.reads_snapshot",
               "test.p.mart_only", "unit_test.p.u"]
        self.assertEqual(rp.tests_reading_marts(m, ids), ["test.p.reads_mart", "test.p.reads_snapshot", "test.p.mart_only"])

    def test_clean_pass_1_list_gives_nothing(self):
        self.assertEqual(rp.tests_reading_marts(_fake_manifest(), ["test.p.only_stg", "test.p.stg_and_int", "unit_test.p.u"]), [])

    def test_unknown_ids_are_ignored(self):
        self.assertEqual(rp.tests_reading_marts(_fake_manifest(), ["test.p.not_in_manifest"]), [])


def _dbt_ls(*args):
    """Run `dbt ls` in the project; return the set of unique_ids, or None if dbt or the project cannot be used."""
    import json
    import subprocess
    dbt = rp.find_dbt()
    if not dbt or not (rp.DBT_DIR / "target" / "manifest.json").exists():
        return None
    p = subprocess.run([dbt, "ls", "--project-dir", str(rp.DBT_DIR), "--output", "json", "--output-keys", "unique_id", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(rp.REPO))
    if p.returncode != 0:
        return None
    return {json.loads(ln)["unique_id"] for ln in p.stdout.splitlines() if ln.strip().startswith("{")}


class RealProjectSelection(unittest.TestCase):
    """Needs dbt and a parsed project (target/manifest.json); skipped otherwise. Reads no Snowflake data."""

    @classmethod
    def setUpClass(cls):
        cls.all = _dbt_ls()
        if cls.all is None:
            return
        cls.p1 = _dbt_ls("--select", *rp.PASS1_PATHS, *rp.INDIRECT)
        cls.p2 = _dbt_ls("--exclude", *rp.PASS1_PATHS, *rp.INDIRECT)

    def setUp(self):
        if self.all is None or self.p1 is None or self.p2 is None:
            self.skipTest("dbt or the parsed project is not available")

    def test_no_test_reading_a_mart_or_snapshot_is_in_pass_1(self):
        import json
        manifest = json.loads((rp.DBT_DIR / "target" / "manifest.json").read_text(encoding="utf-8"))
        bad = rp.tests_reading_marts(manifest, sorted(self.p1))
        self.assertEqual(bad, [], "tests in pass 1 that read a mart or snapshot: %s" % bad)

    def test_pass_1_and_pass_2_cover_the_project_exactly(self):
        self.assertEqual(self.p1 & self.p2, set(), "nodes in BOTH passes")
        self.assertEqual(self.all - (self.p1 | self.p2), set(), "nodes in NEITHER pass")
        self.assertEqual((self.p1 | self.p2) - self.all, set())


if __name__ == "__main__":
    unittest.main()
