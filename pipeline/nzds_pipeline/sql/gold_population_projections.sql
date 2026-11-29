-- Build Gold Disability Demand Projections (2023-2053) by combining 2023 Census 5-year age-specific
-- regional disability prevalence (CEN23_HAD_029) with Stats NZ National (POPPR_NAT_007) and
-- Subnational Regional Council (POPPR_SUB_014) population projections.

WITH age_rates AS (
    SELECT
        geography,
        pop_age_code,
        age_band_5yr,
        life_stage,
        SUM(CASE WHEN role = 'disabled' THEN obs_value ELSE 0.0 END) AS cen23_disabled_count,
        SUM(CASE WHEN role = 'total_stated' THEN obs_value ELSE 0.0 END) AS cen23_total_stated
    FROM stats_nz_age_prev_raw
    WHERE obs_value IS NOT NULL
    GROUP BY geography, pop_age_code, age_band_5yr, life_stage
),
rates_clean AS (
    SELECT
        geography,
        pop_age_code,
        age_band_5yr,
        life_stage,
        cen23_disabled_count,
        cen23_total_stated,
        CASE
            WHEN cen23_total_stated >= 20.0 THEN cen23_disabled_count / cen23_total_stated
            ELSE NULL
        END AS disab_prevalence_prop
    FROM age_rates
),
band_projections AS (
    SELECT
        p.flow_id,
        p.geography,
        p.year,
        p.scenario,
        p.age_band_5yr,
        p.life_stage,
        p.projected_pop,
        ROUND(100.0 * r.disab_prevalence_prop, 2) AS cen23_disab_rate_pct,
        ROUND(p.projected_pop * r.disab_prevalence_prop, 0) AS projected_disabled_pop,
        ROUND(p.projected_pop * (1.0 - r.disab_prevalence_prop), 0) AS projected_nondisabled_pop
    FROM stats_nz_poppr_raw p
    INNER JOIN rates_clean r
        ON r.geography = p.geography
       AND r.pop_age_code = p.pop_age_code
    WHERE p.projected_pop IS NOT NULL
      AND r.disab_prevalence_prop IS NOT NULL
)
SELECT
    flow_id,
    geography,
    year,
    scenario,
    life_stage,
    SUM(projected_pop) AS projected_total_pop_5plus,
    SUM(projected_disabled_pop) AS projected_disabled_pop,
    SUM(projected_nondisabled_pop) AS projected_nondisabled_pop,
    ROUND(100.0 * SUM(projected_disabled_pop) / NULLIF(SUM(projected_pop), 0.0), 2) AS implied_disabled_share_pct
FROM band_projections
GROUP BY flow_id, geography, year, scenario, life_stage

UNION ALL

SELECT
    flow_id,
    geography,
    year,
    scenario,
    'All ages (5+)' AS life_stage,
    SUM(projected_pop) AS projected_total_pop_5plus,
    SUM(projected_disabled_pop) AS projected_disabled_pop,
    SUM(projected_nondisabled_pop) AS projected_nondisabled_pop,
    ROUND(100.0 * SUM(projected_disabled_pop) / NULLIF(SUM(projected_pop), 0.0), 2) AS implied_disabled_share_pct
FROM band_projections
GROUP BY flow_id, geography, year, scenario
