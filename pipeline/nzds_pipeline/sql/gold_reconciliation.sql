-- Reconcile overlapping upstream agency cells (MoH NZHS, Stats NZ HLFS, Stats NZ Census) against Whaikaha baseline

WITH upstream_candidates AS (
    -- 1. Ministry of Health NZHS overlapping slices
    SELECT
        source_name,
        indicator,
        age,
        ethnicity,
        gender,
        disability_status,
        standardisation,
        category,
        date,
        value AS upstream_value,
        provenance
    FROM moh_nzhs_raw

    UNION ALL

    -- 2. Stats NZ HLFS 2025 wages mapped to exact Whaikaha baseline indicator name
    SELECT
        'Stats NZ - HLFS' AS source_name,
        'Median weekly income from wages and salaries for employed adults' AS indicator,
        age,
        ethnicity,
        gender,
        disability_status,
        standardisation,
        category,
        date,
        value AS upstream_value,
        provenance
    FROM silver_hlfs
    WHERE indicator = 'Median weekly income from wages and salaries (HLFS 2017–2025)'
      AND date = '2025'
      AND age IN ('15-64 years', '15 years and over')
),
baseline_dedup AS (
    -- Pick All-ethnicity, All-gender baseline rows for clean 1:1 audit
    SELECT
        source,
        indicator,
        age,
        ethnicity,
        gender,
        disability_status,
        standardisation,
        category,
        date,
        AVG(value) AS baseline_value
    FROM whaikaha_baseline
    WHERE is_both_arms = 1
      AND value IS NOT NULL
    GROUP BY
        source,
        indicator,
        age,
        ethnicity,
        gender,
        disability_status,
        standardisation,
        category,
        date
)
SELECT
    u.source_name,
    u.indicator,
    u.age,
    u.ethnicity,
    u.gender,
    u.disability_status,
    u.date,
    b.baseline_value,
    u.upstream_value,
    CASE
        WHEN b.baseline_value IS NULL OR u.upstream_value IS NULL THEN CAST(NULL AS DOUBLE)
        ELSE ROUND(ABS(b.baseline_value - u.upstream_value), 3)
    END AS abs_diff,
    CASE
        WHEN b.baseline_value IS NULL THEN 'upstream_only'
        WHEN ABS(b.baseline_value - u.upstream_value) < 0.05 THEN 'exact'
        WHEN ABS(b.baseline_value - u.upstream_value) <= 0.5 THEN 'rounding'
        ELSE 'drift'
    END AS status,
    u.provenance
FROM upstream_candidates u
LEFT JOIN baseline_dedup b
    ON b.source = u.source_name
   AND b.indicator = u.indicator
   AND b.age = u.age
   AND b.ethnicity = u.ethnicity
   AND b.gender = u.gender
   AND b.disability_status = u.disability_status
   AND b.standardisation = u.standardisation
   AND b.category = u.category
   AND b.date = u.date
