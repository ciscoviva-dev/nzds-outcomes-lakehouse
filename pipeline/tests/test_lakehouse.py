"""Unit and Delta Lake SQL integration tests for standalone nzds_pipeline."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PIPELINE_ROOT = Path(__file__).resolve().parent.parent
if str(PIPELINE_ROOT) not in sys.path:
    sys.path.insert(0, str(PIPELINE_ROOT))

from nzds_pipeline.config import PipelineConfig, resolve_storage_options  # noqa: E402
from nzds_pipeline.connectors.sdmx_metadata import (  # noqa: E402
    build_sdmx_filter_key,
    parse_sdmx_structure_xml,
    select_target_geo_codes,
)
from nzds_pipeline.lakehouse import Lakehouse  # noqa: E402


class TestStandaloneDeltaLakehouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = PipelineConfig.from_env()
        cls.lake = Lakehouse(cls.config)

    def test_azure_adls_storage_options_resolution(self) -> None:
        uri = "abfss://nzds@whaikahadatalake.dfs.core.windows.net/lakehouse"
        opts = resolve_storage_options(uri, env={"AZURE_USE_AZURE_CLI": "true"})
        self.assertEqual(opts, {"use_azure_cli": "true", "account_name": "whaikahadatalake"})
        self.assertIsNone(resolve_storage_options("C:/local/lakehouse", env={}))

    def test_sdmx_dsd_parsing_and_geo_filtering(self) -> None:
        dsd_path = self.config.raw_cache_dir / "dsd_CEN23_HAD_058.xml"
        if dsd_path.exists():
            xml_text = dsd_path.read_text(encoding="utf-8")
        else:
            from xml.sax.saxutils import escape
            dims_rows = self.lake.query_sql(
                "SELECT position, dim_id, codelist_id FROM d WHERE flow_id = 'CEN23_HAD_058' ORDER BY position",
                {"d": ("bronze", "meta_dimensions")},
            ).to_pylist()
            cl_rows = self.lake.query_sql(
                "SELECT code, raw_label AS label FROM c WHERE codelist_id = 'CL_CEN23_GEO_008'",
                {"c": ("bronze", "meta_codelists")},
            ).to_pylist()
            codes_xml = "".join(
                f'<Code id="{escape(str(r["code"]))}"><Name>{escape(str(r["label"]))}</Name></Code>'
                for r in cl_rows
            )
            dims_xml = "".join(
                f'<Dimension id="{escape(str(r["dim_id"]))}" position="{int(r["position"])}">'
                f'<LocalRepresentation><Enumeration><Ref id="{escape(str(r["codelist_id"]))}"/></Enumeration></LocalRepresentation>'
                f"</Dimension>"
                for r in dims_rows
            )
            xml_text = (
                f'<Structure><Structures>'
                f'<Dataflows><Dataflow id="CEN23_HAD_058"><Name>Employment</Name></Dataflow></Dataflows>'
                f'<Codelists><Codelist id="CL_CEN23_GEO_008">{codes_xml}</Codelist></Codelists>'
                f'<DataStructures><DataStructure id="DSD"><DataStructureComponents>'
                f'<DimensionList>{dims_xml}</DimensionList>'
                f'</DataStructureComponents></DataStructure></DataStructures>'
                f'</Structures></Structure>'
            )
        st = parse_sdmx_structure_xml(xml_text, "CEN23_HAD_058")
        self.assertEqual(len(st.dimensions), 7)
        geo_cl = st.codelists["CL_CEN23_GEO_008"]
        geos = select_target_geo_codes(geo_cl)
        # National (1) + 16 Regional Councils + 4 Health Regions = 21 geographies
        self.assertEqual(len(geos), 21)
        self.assertIn("9999", geos)
        self.assertNotIn("076", geos)  # Excludes duplicate Auckland Territorial Authority

        key = build_sdmx_filter_key(st, dim_filters={"CEN23_YEAR_001": ["2018", "2023"]})
        self.assertTrue(key.startswith("2018+2023."))
        self.assertIn("9999", key)

    def test_medallion_delta_tables_and_sql_querybuilder(self) -> None:
        self.assertTrue(self.lake.exists("bronze", "whaikaha_baseline"))
        self.assertTrue(self.lake.exists("bronze", "meta_codelists"))
        self.assertTrue(self.lake.exists("silver", "census_rates"))
        self.assertTrue(self.lake.exists("gold", "outcomes_mart"))
        self.assertTrue(self.lake.exists("gold", "reconciliation_audit"))

        summary = self.lake.query_sql(
            """
            SELECT tier,
                   COUNT(DISTINCT indicator) AS indicators,
                   COUNT(DISTINCT geography) AS geographies,
                   SUM(CASE WHEN value IS NOT NULL THEN 1 ELSE 0 END) AS populated_rows,
                   SUM(CASE WHEN suppression = 'S' THEN 1 ELSE 0 END) AS suppressed_rows
            FROM mart
            GROUP BY tier
            """,
            {"mart": ("gold", "outcomes_mart")},
        ).to_pylist()
        by_tier = {r["tier"]: r for r in summary}

        self.assertEqual(by_tier["baseline"]["indicators"], 45)
        self.assertEqual(by_tier["baseline"]["populated_rows"], 7344)
        self.assertEqual(by_tier["baseline"]["suppressed_rows"], 109)

        self.assertEqual(by_tier["extended"]["indicators"], 16)
        self.assertEqual(by_tier["extended"]["geographies"], 21)
        self.assertGreater(by_tier["extended"]["populated_rows"], 35000)

        # Verify Gold Disability Demand Projections (2023-2053)
        self.assertTrue(self.lake.exists("gold", "disability_demand_projections"))
        proj = self.lake.query_sql(
            """
            SELECT year, ROUND(projected_disabled_pop, 0) AS dis_pop, implied_disabled_share_pct
            FROM proj
            WHERE flow_id = 'POPPR_NAT_007'
              AND geography = 'New Zealand'
              AND scenario = 'P50'
              AND life_stage = '85 years and over'
              AND year IN ('2025', '2040', '2051')
            ORDER BY year
            """,
            {"proj": ("gold", "disability_demand_projections")},
        ).to_pylist()
        self.assertEqual(len(proj), 3)
        # 85+ disabled population more than doubles between 2025 and 2051
        self.assertGreater(proj[2]["dis_pop"], proj[0]["dis_pop"] * 2.0)

    def test_census_rates_bounds_and_suppression_integrity(self) -> None:
        bad = self.lake.query_sql(
            """
            SELECT COUNT(*) AS bad_rows
            FROM census
            WHERE (value IS NOT NULL AND (value < 0.0 OR value > 100.0))
               OR (suppression = 'S' AND value IS NOT NULL)
            """,
            {"census": ("silver", "census_rates")},
        ).to_pylist()[0]["bad_rows"]
        self.assertEqual(bad, 0)

    def test_reconciliation_audit_detects_matches_and_hlfs_revision(self) -> None:
        rec = self.lake.query_sql(
            """
            SELECT source_name, status, COUNT(*) AS n
            FROM rec
            GROUP BY source_name, status
            """,
            {"rec": ("gold", "reconciliation_audit")},
        ).to_pylist()
        moh_exact = [r["n"] for r in rec if r["source_name"] == "Ministry of Health - NZHS" and r["status"] == "exact"]
        self.assertEqual(moh_exact, [6])

        hlfs_total = sum(r["n"] for r in rec if r["source_name"] == "Stats NZ - HLFS")
        self.assertEqual(hlfs_total, 4)


if __name__ == "__main__":
    unittest.main()
