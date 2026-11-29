-- Decode multi-year HLFS Income & Earnings (INC_INC_012, INC_INC_016) via SDMX Codelist joins

SELECT
    CASE
        WHEN r.flow_id = 'INC_INC_012' AND r.income_source_code = '2' AND r.measure_code = 'MED_WEEK_INC'
            THEN 'Median weekly income from wages and salaries (HLFS 2017–2025)'
        WHEN r.flow_id = 'INC_INC_012' AND r.income_source_code = '3' AND r.measure_code = 'MED_WEEK_INC'
            THEN 'Median weekly government transfer income (HLFS 2017–2025)'
        WHEN r.flow_id = 'INC_INC_016' AND r.measure_code = 'MED_HOUR_EARN'
            THEN 'Median hourly earnings from wages and salaries (HLFS 2017–2025)'
    END AS indicator,
    'Stats NZ - HLFS' AS source,
    'Employment' AS outcome_area,
    'Supporting' AS measure_type,
    'All' AS gender,
    COALESCE(cl_age.canonical_label, r.age_code) AS age,
    'All' AS ethnicity,
    COALESCE(cl_dis.canonical_label, r.disab_code) AS disability_status,
    'No category' AS category,
    'Non-standardised' AS standardisation,
    '1 year' AS collection_period,
    SUBSTR(r.period_code, 1, 4) AS date,
    'New Zealand' AS geography,
    CASE
        WHEN r.measure_code = 'MED_HOUR_EARN' THEN 'Hourly dollars'
        ELSE 'Median dollars'
    END AS unit,
    CAST(NULL AS DOUBLE) AS numerator_count,
    CAST(NULL AS DOUBLE) AS denominator_count,
    ROUND(r.obs_value, 2) AS value,
    CAST(NULL AS DOUBLE) AS low,
    CAST(NULL AS DOUBLE) AS high,
    CASE WHEN r.obs_value IS NULL THEN 'S' ELSE '' END AS suppression,
    'extended' AS tier,
    'stats_nz_sdmx:' || r.flow_id AS provenance
FROM stats_nz_hlfs_raw r
LEFT JOIN meta_codelists cl_dis
    ON cl_dis.codelist_id = 'CL_DISABLED_' || r.flow_id
   AND cl_dis.code = r.disab_code
LEFT JOIN meta_codelists cl_age
    ON cl_age.codelist_id = 'CL_AGEGP_' || r.flow_id
   AND cl_age.code = r.age_code
WHERE r.disab_code IN ('1', '2')
  AND (
      (r.flow_id = 'INC_INC_012' AND r.income_source_code IN ('2', '3') AND r.measure_code = 'MED_WEEK_INC')
      OR (r.flow_id = 'INC_INC_016' AND r.measure_code = 'MED_HOUR_EARN')
  )
