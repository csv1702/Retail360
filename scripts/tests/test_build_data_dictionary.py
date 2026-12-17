"""Unit tests for scripts/build_data_dictionary.py (no Snowflake, no dbt needed; uses a tiny fake manifest and catalog). Run:
   python -m unittest discover -s scripts/tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_data_dictionary as bd  # noqa: E402


def fake(desc_b="B column"):
    manifest = {
        "nodes": {
            "model.p.a": {"resource_type": "model", "name": "a", "schema": "STAGING", "description": "A model",
                          "depends_on": {"nodes": []}, "columns": {"id": {"description": "A id"}}},
            "snapshot.p.s": {"resource_type": "snapshot", "name": "s", "schema": "MARTS", "description": "",
                             "depends_on": {"nodes": ["model.p.a"]}, "columns": {"id": {"description": ""}}},
            "test.p.t1": {"resource_type": "test", "name": "t1", "column_name": "id", "attached_node": "model.p.a",
                          "test_metadata": {"name": "unique", "kwargs": {"column_name": "id", "model": "x"}}},
        },
        "sources": {"source.p.raw.b": {"resource_type": "source", "name": "b", "schema": "RAW", "description": "",
                                       "columns": {"x": {"description": desc_b}}}},
    }
    catalog = {
        "nodes": {
            "model.p.a": {"columns": {"ID": {"name": "ID", "type": "NUMBER", "index": 1}}},
            "snapshot.p.s": {"columns": {"ID": {"name": "ID", "type": "NUMBER", "index": 1},
                                         "DBT_UPDATED_AT": {"name": "DBT_UPDATED_AT", "type": "TIMESTAMP_NTZ", "index": 2}}},
        },
        "sources": {"source.p.raw.b": {"columns": {"X": {"name": "X", "type": "TEXT", "index": 1}}}},
    }
    return manifest, catalog


class Gather(unittest.TestCase):
    def test_clean_input_has_no_problems(self):
        objects, problems = bd.gather(*fake())
        self.assertEqual(problems, [])
        self.assertEqual([o["layer"] for o in objects], ["RAW", "STAGING", "MARTS"])

    def test_missing_description_is_reported(self):
        _o, problems = bd.gather(*fake(desc_b=""))
        self.assertTrue(any("b.x: no description" in p for p in problems))

    def test_snapshot_inherits_upstream_and_dbt_metadata(self):
        objects, problems = bd.gather(*fake())
        snap = next(o for o in objects if o["name"] == "s")
        cols = {c["name"]: c for c in snap["columns"]}
        self.assertEqual(cols["id"]["desc"], "A id")
        self.assertIn("inherited", cols["id"]["origin"])
        self.assertEqual(cols["dbt_updated_at"]["origin"], "dbt metadata")

    def test_column_missing_from_catalog_is_reported(self):
        manifest, catalog = fake()
        del catalog["nodes"]["model.p.a"]
        _o, problems = bd.gather(manifest, catalog)
        self.assertTrue(any("missing from the catalog" in p for p in problems))

    def test_documented_column_not_in_table_is_reported(self):
        manifest, catalog = fake()
        manifest["nodes"]["model.p.a"]["columns"]["ghost"] = {"description": "x"}
        _o, problems = bd.gather(manifest, catalog)
        self.assertTrue(any("a.ghost" in p for p in problems))

    def test_generic_test_is_listed_on_column(self):
        objects, _p = bd.gather(*fake())
        a = next(o for o in objects if o["name"] == "a")
        self.assertEqual(a["columns"][0]["tests"], ["unique"])


class LiveCheck(unittest.TestCase):
    def rows(self):
        out = []
        for schema, table, _d, cols in bd.HAND_TABLES:
            for i, (name, typ, nullable, *_r) in enumerate(cols, 1):
                out.append({"TABLE_SCHEMA": schema, "TABLE_NAME": table, "ORDINAL_POSITION": i,
                            "COLUMN_NAME": name, "DATA_TYPE": typ, "IS_NULLABLE": nullable})
        return out

    def test_matching_snowflake_has_no_problems(self):
        self.assertEqual(bd.check_live(self.rows()), [])

    def test_type_change_is_reported(self):
        rows = self.rows()
        rows[0]["DATA_TYPE"] = "NUMBER"
        self.assertTrue(bd.check_live(rows))

    def test_extra_column_in_snowflake_is_reported(self):
        rows = self.rows()
        rows.append({"TABLE_SCHEMA": "RAW", "TABLE_NAME": "AUDIT_LOG", "ORDINAL_POSITION": 99,
                     "COLUMN_NAME": "NEW_COL", "DATA_TYPE": "TEXT", "IS_NULLABLE": "YES"})
        self.assertTrue(bd.check_live(rows))

    def test_missing_table_is_reported(self):
        rows = [r for r in self.rows() if r["TABLE_NAME"] != "AUDIT_LOG"]
        self.assertTrue(any("AUDIT_LOG" in p for p in bd.check_live(rows)))


class Render(unittest.TestCase):
    def test_pipe_in_text_is_escaped(self):
        self.assertEqual(bd.cell("a|b\nc"), "a\\|b c")

    def test_render_has_both_parts_and_lineage_columns(self):
        text = bd.render(bd.gather(*fake())[0])
        self.assertIn("Part 1", text)
        self.assertIn("HAND-MAINTAINED", text)
        self.assertIn("`_source_file`", text)
        self.assertIn("`_loaded_at`", text)


if __name__ == "__main__":
    unittest.main()
