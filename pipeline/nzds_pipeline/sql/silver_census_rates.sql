-- Decode 2018 & 2023 Census cubes via SDMX Codelist joins and compute rates from Total stated denominators.
-- Enforces Stats NZ RR3 small-cell quality rules:
--   1. Confidentialised ('c') cells or Total stated denominators < 20 are suppressed ('S').
--   2. Independent RR3 (base-3) rounding where numerator slightly exceeds denominator (e.g. 189/186) is clamped to 100.0%.

WITH matched AS (
    SELECT
        s.indicator_name AS indicator,
        s.outcome_area,
        s.measure_type,
        s.flow_id,
        s.role,
        r.year_code AS date,
        COALESCE(cl_geo.canonical_label, 'New Zealand') AS geography,
        COALESCE(cl_age.canonical_label, 'All ages') AS age,
        COALESCE(cl_eth.canonical_label, 'All') AS ethnicity,
        COALESCE(cl_gen.canonical_label, 'All') AS gender,
        COALESCE(cl_dis.canonical_label, r.disab_code) AS disability_status,
        r.obs_value,
        CASE WHEN r.obs_status = 'c' OR r.obs_value IS NULL THEN 1 ELSE 0 END AS is_sup
    FROM stats_nz_census_raw r
    INNER JOIN meta_census_specs s
        ON s.flow_id = r.flow_id
       AND s.target_dim = r.target_dim
       AND s.target_code = r.target_code
    LEFT JOIN meta_codelists cl_geo
        ON cl_geo.codelist_id = 'CL_CEN23_GEO_008'
       AND cl_geo.code = r.geo_code
    LEFT JOIN meta_codelists cl_dis
        ON cl_dis.codelist_id = 'CL_CEN23_ACT_002'
       AND cl_dis.code = r.disab_code
    LEFT JOIN meta_codelists cl_eth
        ON cl_eth.codelist_id = 'CL_CEN23_ETH_002'
       AND cl_eth.code = r.eth_code
    LEFT JOIN meta_codelists cl_age
        ON cl_age.codelist_id = r.age_cl_id
       AND cl_age.code = r.age_code
    LEFT JOIN meta_codelists cl_gen
        ON cl_gen.codelist_id = 'CL_CEN23_GEN_002'
       AND cl_gen.code = r.gen_code
    WHERE r.disab_code IN ('00', '01')
),
paired AS (
    SELECT
        indicator,
        outcome_area,
        measure_type,
        flow_id,
        date,
        geography,
        age,
        ethnicity,
        gender,
        disability_status,
        SUM(CASE WHEN role = 'numerator' THEN obs_value ELSE 0.0 END) AS numerator_count,
        SUM(CASE WHEN role = 'denominator' THEN obs_value ELSE 0.0 END) AS denominator_count,
        MAX(is_sup) AS any_suppressed,
        COUNT(CASE WHEN role = 'denominator' THEN 1 END) AS denom_parts
    FROM matched
    GROUP BY
        indicator,
        outcome_area,
        measure_type,
        flow_id,
        date,
        geography,
        age,
        ethnicity,
        gender,
        disability_status
)
SELECT
    indicator,
    'Stats NZ - Census' AS source,
    outcome_area,
    measure_type,
    gender,
    age,
    ethnicity,
    disability_status,
    'No category' AS category,
    'Non-standardised' AS standardisation,
    'Census' AS collection_period,
    date,
    geography,
    'Percentage' AS unit,
    CASE WHEN any_suppressed = 1 THEN CAST(NULL AS DOUBLE) ELSE numerator_count END AS numerator_count,
    CASE WHEN any_suppressed = 1 THEN CAST(NULL AS DOUBLE) ELSE denominator_count END AS denominator_count,
    CASE
        WHEN any_suppressed = 1 OR denom_parts = 0 OR denominator_count < 20.0 THEN CAST(NULL AS DOUBLE)
        ELSE LEAST(100.0, ROUND(100.0 * numerator_count / denominator_count, 1))
    END AS value,
    CAST(NULL AS DOUBLE) AS low,
    CAST(NULL AS DOUBLE) AS high,
    CASE
        WHEN any_suppressed = 1 OR denom_parts = 0 OR denominator_count < 20.0 THEN 'S'
        ELSE ''
    END AS suppression,
    'extended' AS tier,
    'stats_nz_sdmx:' || flow_id AS provenance
FROM paired
