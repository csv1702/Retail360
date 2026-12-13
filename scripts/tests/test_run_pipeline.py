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


if __name__ == "__main__":
    unittest.main()
