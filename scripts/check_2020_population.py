
from pathlib import Path

import geopandas as gpd
import pandas as pd


# Project folders
PROJECT_ROOT = Path(__file__).resolve().parent.parent

GEOGRAPHY_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "population"
    / "2020"
    / "blocks_geography"
    / "Blocks.shp"
)

POPULATION_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "population"
    / "2020"
    / "blocks_population"
    / "Blocks_Pop.txt"
)


def main():
    """Validate 2020 census block geography and population data."""

    print("Reading population table...")

    population = pd.read_csv(
        POPULATION_FILE,
        dtype={"SCTBKEY": str, "CTBKEY": str},
    )

    print("Reading census block boundaries...")

    blocks = gpd.read_file(GEOGRAPHY_FILE)

    # Compare the join keys as text to preserve leading zeros.
    population["SCTBKEY"] = population["SCTBKEY"].str.strip()
    blocks["SCTBKEY"] = blocks["SCTBKEY"].astype(str).str.strip()

    print("\n--- File sizes ---")
    print(f"Population records: {len(population):,}")
    print(f"Geographic blocks: {len(blocks):,}")

    print("\n--- Population data checks ---")
    print(f"Population columns: {population.columns.tolist()}")
    print(f"Missing population counts: {population['total'].isna().sum():,}")
    print(f"Negative population counts: {(population['total'] < 0).sum():,}")
    print(f"Total Texas population in file: {population['total'].sum():,}")

    print("\n--- Join-key checks ---")
    print(
        "Duplicate population SCTBKEY values:",
        population["SCTBKEY"].duplicated().sum(),
    )
    print(
        "Duplicate geographic SCTBKEY values:",
        blocks["SCTBKEY"].duplicated().sum(),
    )

    population_keys = set(population["SCTBKEY"].dropna())
    geography_keys = set(blocks["SCTBKEY"].dropna())

    matched = population_keys & geography_keys

    print(f"Population keys: {len(population_keys):,}")
    print(f"Geographic keys: {len(geography_keys):,}")
    print(f"Matching keys: {len(matched):,}")
    print(f"Population keys without boundaries: {len(population_keys - geography_keys):,}")
    print(f"Geographic keys without population records: {len(geography_keys - population_keys):,}")

    print("\n--- Geography checks ---")
    print(f"Coordinate system: {blocks.crs}")
    print(f"Empty geometries: {blocks.geometry.is_empty.sum():,}")
    print(f"Missing geometries: {blocks.geometry.isna().sum():,}")

    print("\nValidation finished. No source files were changed.")


if __name__ == "__main__":
    main()
