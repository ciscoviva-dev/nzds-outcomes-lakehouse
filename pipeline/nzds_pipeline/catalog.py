"""Declarative catalog of Stats NZ SDMX Expansion Pack tables and indicator definitions."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CensusIndicatorSpec:
    flow_id: str
    indicator_name: str
    outcome_area: str
    measure_type: str
    target_dim: str
    numerator_codes: list[str]
    denominator_codes: list[str]  # Usually ['777'] or ['7777'] ("Total stated")
    fixed_dims: dict[str, str] = field(default_factory=dict)  # Extra dimensions pinned to Total (e.g. TIH='99')
    dim_filters: dict[str, list[str]] = field(default_factory=dict)  # SDMX URL dimension filter overrides


# Common demographic codes in CEN23 cubes to keep pulls fast (<1 MB) while preserving full breakdowns
CEN23_YEARS = ["2018", "2023"]
CEN23_DISAB = ["00", "01"]  # Not disabled, Disabled
CEN23_ETH = ["999", "1", "2", "3", "4", "5"]  # All, European, Māori, Pacific Peoples, Asian, MELAA
CEN23_GEN = ["99", "1", "2", "3"]  # All, Male, Female, Another gender
CEN23_BROAD_AGES = ["99", "2", "3", "4"]  # Total (15+ or 5+), 15-29, 30-64, 65+
CEN23_ALL_AGES = ["99", "1", "2", "3", "4"]  # Total (5+), 5-14, 15-29, 30-64, 65+


HLFS_FLOWS = ["INC_INC_012", "INC_INC_016"]

POPPR_FLOWS = ["POPPR_NAT_007", "POPPR_SUB_014"]
AGE_PREVALENCE_FLOW = "CEN23_HAD_029"

# 5-year age codes (5-9 up to 90+) mapped between CEN23_AGE_011 and POPPR AGE dimensions
AGE_5YR_MAP: list[tuple[str, str, str, str]] = [
    ("02", "AGE0509", "5-9 years", "5-14 years"),
    ("03", "AGE1014", "10-14 years", "5-14 years"),
    ("04", "AGE1519", "15-19 years", "15-64 years"),
    ("05", "AGE2024", "20-24 years", "15-64 years"),
    ("06", "AGE2529", "25-29 years", "15-64 years"),
    ("07", "AGE3034", "30-34 years", "15-64 years"),
    ("08", "AGE3539", "35-39 years", "15-64 years"),
    ("09", "AGE4044", "40-44 years", "15-64 years"),
    ("10", "AGE4549", "45-49 years", "15-64 years"),
    ("11", "AGE5054", "50-54 years", "15-64 years"),
    ("12", "AGE5559", "55-59 years", "15-64 years"),
    ("13", "AGE6064", "60-64 years", "15-64 years"),
    ("14", "AGE6569", "65-69 years", "65-84 years"),
    ("15", "AGE7074", "70-74 years", "65-84 years"),
    ("16", "AGE7579", "75-79 years", "65-84 years"),
    ("17", "AGE8084", "80-84 years", "65-84 years"),
    ("18", "AGE8589", "85-89 years", "85 years and over"),
    ("19", "AGE9000", "90 years and over", "85 years and over"),
]

CENSUS_SPECS: list[CensusIndicatorSpec] = [
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_058",
        indicator_name="Percentage of adults employed (Census regional)",
        outcome_area="Employment",
        measure_type="Primary",
        target_dim="CEN23_WLF_002",
        numerator_codes=["1", "2"],  # Employed Full-time + Employed Part-time
        denominator_codes=["77"],    # Total stated - work and labour force status
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_WLF_002": ["1", "2", "77"],
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_007": CEN23_BROAD_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_026",
        indicator_name="Percentage of adults with a bachelor's degree or higher (Census regional)",
        outcome_area="Education",
        measure_type="Primary",
        target_dim="CEN23_QUA_002",
        numerator_codes=["007", "008", "009", "010"],  # Bachelor, Postgrad/Honours, Masters, Doctorate
        denominator_codes=["7777"],                    # Total stated - highest qualification
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_QUA_002": ["007", "008", "009", "010", "7777"],
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_007": CEN23_BROAD_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_033",
        indicator_name="Percentage of people who speak New Zealand Sign Language (Census regional)",
        outcome_area="Vision and principles",
        measure_type="Supporting",
        target_dim="CEN23_LAN_001",
        numerator_codes=["15"],   # New Zealand Sign Language
        denominator_codes=["777"],  # Total stated - languages spoken
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_LAN_001": ["02", "15", "777"],  # Fetch both Māori & NZSL in one pull!
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_013": CEN23_ALL_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_033",
        indicator_name="Percentage of people who speak te reo Māori (Census regional)",
        outcome_area="Vision and principles",
        measure_type="Supporting",
        target_dim="CEN23_LAN_001",
        numerator_codes=["02"],   # Māori language
        denominator_codes=["777"],
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_LAN_001": ["02", "15", "777"],
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_013": CEN23_ALL_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_050",
        indicator_name="Percentage of people living in damp dwellings (Census regional)",
        outcome_area="Housing",
        measure_type="Primary",
        target_dim="CEN23_HOD_003",
        numerator_codes=["01", "02"],  # Always damp + Sometimes damp
        denominator_codes=["777"],     # Total stated - dwelling dampness
        fixed_dims={"CEN23_TIH_001": "99", "CEN23_HOD_004": "999"},
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_TIH_001": ["99"],
            "CEN23_HOD_003": ["01", "02", "777"],
            "CEN23_HOD_004": ["999"],
            "CEN23_AGE_013": CEN23_ALL_AGES,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HOU_102",
        indicator_name="Percentage of people experiencing severe housing deprivation (homelessness)",
        outcome_area="Housing",
        measure_type="Supporting",
        target_dim="CEN23_HUD_003",
        numerator_codes=["1"],         # Severely housing deprived (homeless)
        denominator_codes=["1", "2"],  # Severely deprived + Not severely deprived (excludes undetermined)
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_HUD_003": ["1", "2"],
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_013": CEN23_ALL_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_043",
        indicator_name="Percentage of people with household internet access (Census regional)",
        outcome_area="Vision and principles",
        measure_type="Supporting",
        target_dim="CEN23_ATD_002",
        numerator_codes=["4"],     # Access to the internet
        denominator_codes=["77"],  # Total stated - access to telecommunication systems
        fixed_dims={"CEN23_EQH_001": "999"},
        dim_filters={
            "CEN23_YEAR_001": ["2023"],
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_ATD_002": ["4", "77"],
            "CEN23_EQH_001": ["999"],
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_013": CEN23_ALL_AGES,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_MAO_032",
        indicator_name="Percentage of people of Māori descent (Census regional)",
        outcome_area="Vision and principles",
        measure_type="Supporting",
        target_dim="CEN23_MAD_002",
        numerator_codes=["01"],     # Māori descent
        denominator_codes=["777"],  # Total stated - Māori descent indicator
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_MAD_002": ["01", "777"],
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_AGE_011": CEN23_ALL_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_034",
        indicator_name="Percentage of adults identifying as Rainbow / LGBTIQ+ (Census regional)",
        outcome_area="Vision and principles",
        measure_type="Supporting",
        target_dim="CEN23_RAI_001",
        numerator_codes=["1"],      # LGBTIQ+
        denominator_codes=["777"],  # Total stated - rainbow/LGBTIQ+ indicator
        dim_filters={
            "CEN23_YEAR_001": ["2023"],
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_RAI_001": ["1", "777"],
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_008": CEN23_BROAD_AGES,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_047",
        indicator_name="Percentage of people living in non-owner-occupied (rented) dwellings (Census regional)",
        outcome_area="Housing",
        measure_type="Supporting",
        target_dim="CEN23_THD_001",
        numerator_codes=["002"],     # Dwelling not owned and not held in a family trust
        denominator_codes=["7777"],  # Total stated - tenure of household
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_THD_001": ["002", "7777"],
            "CEN23_ETH_002": CEN23_ETH,
            "CEN23_AGE_013": CEN23_ALL_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_051",
        indicator_name="Percentage of renters renting from a private landlord, trust, or business (Census regional)",
        outcome_area="Housing",
        measure_type="Supporting",
        target_dim="CEN23_SLH_001",
        numerator_codes=["1"],     # Private person, trust, or business
        denominator_codes=["77"],  # Total stated - sector of landlord
        fixed_dims={"CEN23_WRD_003": "999"},
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_WRD_003": ["999"],
            "CEN23_SLH_001": ["1", "3", "77"],  # Fetch both Private & Kāinga Ora in one pull!
            "CEN23_AGE_013": CEN23_ALL_AGES,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_051",
        indicator_name="Percentage of renters living in Kāinga Ora public housing (Census regional)",
        outcome_area="Housing",
        measure_type="Supporting",
        target_dim="CEN23_SLH_001",
        numerator_codes=["3"],     # Kāinga Ora/Housing NZ
        denominator_codes=["77"],  # Total stated - sector of landlord
        fixed_dims={"CEN23_WRD_003": "999"},
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_WRD_003": ["999"],
            "CEN23_SLH_001": ["1", "3", "77"],
            "CEN23_AGE_013": CEN23_ALL_AGES,
        },
    ),
    CensusIndicatorSpec(
        flow_id="CEN23_HAD_055",
        indicator_name="Percentage of employed adults working from home (Census regional)",
        outcome_area="Employment",
        measure_type="Supporting",
        target_dim="CEN23_TWO_002",
        numerator_codes=["001"],     # Work at home
        denominator_codes=["7777"],  # Total stated - main means of travel to work
        dim_filters={
            "CEN23_YEAR_001": CEN23_YEARS,
            "CEN23_ACT_002": CEN23_DISAB,
            "CEN23_TWO_002": ["001", "7777"],
            "CEN23_AGE_007": CEN23_BROAD_AGES,
            "CEN23_GEN_002": CEN23_GEN,
        },
    ),
]


def unique_flow_ids() -> list[str]:
    seen: list[str] = []
    for fid in [*HLFS_FLOWS, *(s.flow_id for s in CENSUS_SPECS), AGE_PREVALENCE_FLOW, *POPPR_FLOWS]:
        if fid not in seen:
            seen.append(fid)
    return seen
