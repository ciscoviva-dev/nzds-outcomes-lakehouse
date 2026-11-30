-- Build canonical Silver/Gold observations combining Whaikaha Baseline and Extended Stats NZ series

SELECT
    b.indicator,
    b.source,
    b.outcome_area,
    b.measure_type,
    b.gender,
    b.age,
    b.ethnicity,
    b.disability_status,
    b.category,
    b.standardisation,
    b.collection_period,
    b.date,
    b.geography,
    b.unit,
    CAST(NULL AS DOUBLE) AS numerator_count,
    CAST(NULL AS DOUBLE) AS denominator_count,
    b.value,
    b.low,
    b.high,
    CASE WHEN b.suppression = 'S' THEN 'S' ELSE '' END AS suppression,
    'baseline' AS tier,
    'whaikaha_baseline_csv' AS provenance
FROM whaikaha_baseline b
WHERE b.is_both_arms = 1
  AND b.disability_status IN ('Disabled', 'Non-disabled')

UNION ALL

SELECT
    h.indicator,
    h.source,
    h.outcome_area,
    h.measure_type,
    h.gender,
    h.age,
    h.ethnicity,
    h.disability_status,
    h.category,
    h.standardisation,
    h.collection_period,
    h.date,
    h.geography,
    h.unit,
    h.numerator_count,
    h.denominator_count,
    h.value,
    h.low,
    h.high,
    h.suppression,
    h.tier,
    h.provenance
FROM silver_hlfs h

UNION ALL

SELECT
    c.indicator,
    c.source,
    c.outcome_area,
    c.measure_type,
    c.gender,
    c.age,
    c.ethnicity,
    c.disability_status,
    c.category,
    c.standardisation,
    c.collection_period,
    c.date,
    c.geography,
    c.unit,
    c.numerator_count,
    c.denominator_count,
    c.value,
    c.low,
    c.high,
    c.suppression,
    c.tier,
    c.provenance
FROM silver_census c
