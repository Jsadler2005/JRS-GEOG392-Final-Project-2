
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio


# --------------------------------------------------
# File paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

BLOCKS_FILE = (
    PROJECT_ROOT / "data/raw/population/2020/blocks_geography/Blocks.shp"
)

POPULATION_FILE = (
    PROJECT_ROOT / "data/raw/population/2020/blocks_population/Blocks_Pop.txt"
)

HOTSPOT_FILE = (
    PROJECT_ROOT
    / "outputs/coexposure_rasters/Coexposure_Hotspots_2020.tif"
)

OUTPUT_FOLDER = PROJECT_ROOT / "outputs/tables"
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

OUTPUT_CSV = OUTPUT_FOLDER / "Population_Exposure_2020.csv"


def main():
    """Estimate 2020 population living in joint PM2.5-LST hotspot blocks."""

    print("Reading census block boundaries...")
    blocks = gpd.read_file(BLOCKS_FILE)

    print("Reading census block population counts...")
    population = pd.read_csv(
        POPULATION_FILE,
        dtype={"SCTBKEY": str},
    )

    # Standardize block IDs before joining.
    blocks["SCTBKEY"] = blocks["SCTBKEY"].astype(str).str.strip()
    population["SCTBKEY"] = population["SCTBKEY"].str.strip()

    # Join population counts to the corresponding block boundaries.
    blocks = blocks.merge(
        population[["SCTBKEY", "total"]],
        on="SCTBKEY",
        how="left",
        validate="one_to_one",
    )

    if blocks["total"].isna().any():
        raise ValueError("Some census blocks did not receive population counts.")

    blocks["total"] = pd.to_numeric(blocks["total"], errors="raise")

    print(f"Census blocks joined: {len(blocks):,}")
    print(f"Total population: {blocks['total'].sum():,}")

    # Read the joint-hotspot raster.
    print("\nReading 2020 joint-hotspot raster...")
    with rasterio.open(HOTSPOT_FILE) as src:
        print(f"Raster CRS: {src.crs}")
        print(f"Raster dimensions: {src.width} x {src.height}")
        print(f"Raster NoData value: {src.nodata}")

        # Reproject block geometries to the raster coordinate system.
        blocks = blocks.to_crs(src.crs)

        # A representative point is guaranteed to lie within each block.
        points = blocks.geometry.representative_point()

        coordinates = [(point.x, point.y) for point in points]

        # Sample the hotspot class at each block's representative point.
        sampled_values = np.array(
            [value[0] for value in src.sample(coordinates)]
        )

        nodata = src.nodata

    # Hotspot raster: 1 = joint hotspot, 0 = not a hotspot,
    # 255 (or the raster's NoData value) = no valid classification.
    valid = np.isin(sampled_values, [0, 1])
    hotspot = sampled_values == 1

    blocks["hotspot_class"] = np.where(
        valid,
        sampled_values,
        -1,
    )

    blocks["population_in_valid_area"] = np.where(
        valid,
        blocks["total"],
        0,
    )

    blocks["population_in_hotspot"] = np.where(
        valid & hotspot,
        blocks["total"],
        0,
    )

    valid_blocks = int(valid.sum())
    hotspot_blocks = int((valid & hotspot).sum())
    valid_population = int(blocks["population_in_valid_area"].sum())
    hotspot_population = int(blocks["population_in_hotspot"].sum())

    if valid_population > 0:
        exposed_percent = 100 * hotspot_population / valid_population
    else:
        exposed_percent = np.nan

    results = pd.DataFrame(
        [
            {
                "Year": 2020,
                "Census_Blocks_Total": len(blocks),
                "Blocks_With_Valid_Raster": valid_blocks,
                "Blocks_Classified_As_Joint_Hotspots": hotspot_blocks,
                "Total_Census_Population": int(blocks["total"].sum()),
                "Population_In_Blocks_With_Valid_Raster": valid_population,
                "Population_In_Joint_Hotspot_Blocks": hotspot_population,
                "Percent_Of_Valid_Area_Population_In_Hotspot_Blocks": (
                    round(exposed_percent, 2)
                ),
                "Assignment_Method": "Representative point per census block",
            }
        ]
    )

    results.to_csv(OUTPUT_CSV, index=False)

    print("\n--- 2020 Population Exposure Results ---")
    print(results.to_string(index=False))
    print(f"\nSaved results to: {OUTPUT_CSV}")
    print("\nThis is a block-level estimate, not an individual health-risk measure.")


if __name__ == "__main__":
    main()
