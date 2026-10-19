
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio


PROJECT_FOLDER = Path(__file__).resolve().parent.parent

PM25_FOLDER = (
    PROJECT_FOLDER / "data" / "processed" / "PM2.5_aligned_to_LST"
)
LST_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST_annual"

OUTPUT_FOLDER = PROJECT_FOLDER / "outputs" / "tables"
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

OUTPUT_CSV = OUTPUT_FOLDER / "Annual_Environmental_Statistics_2000_2023.csv"


def read_valid_values(dataset):
    """Read raster values and identify valid pixels."""
    values = dataset.read(1).astype(np.float64)

    valid = np.isfinite(values)

    if dataset.nodata is not None and np.isfinite(dataset.nodata):
        valid &= values != dataset.nodata

    return values, valid


def calculate_stats(values):
    """Calculate summary statistics from valid raster values."""
    return {
        "Mean": float(np.mean(values)),
        "Minimum": float(np.min(values)),
        "Maximum": float(np.max(values)),
        "Standard_Deviation": float(np.std(values)),
    }


def main():
    results = []

    print("--- CALCULATING ANNUAL ENVIRONMENTAL STATISTICS ---")

    for year in range(2000, 2024):
        pm_path = PM25_FOLDER / f"PM25_Aligned_to_LST_{year}.tif"
        lst_path = LST_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"

        if not pm_path.exists() or not lst_path.exists():
            print(f"ERROR: Missing raster for {year}.")
            continue

        with rasterio.open(pm_path) as pm, rasterio.open(lst_path) as lst:
            same_grid = (
                pm.crs == lst.crs
                and pm.width == lst.width
                and pm.height == lst.height
                and pm.transform == lst.transform
            )

            if not same_grid:
                print(f"ERROR: Grid mismatch in {year}; skipping.")
                continue

            pm_values, pm_valid = read_valid_values(pm)
            lst_values, lst_valid = read_valid_values(lst)

            common_valid = pm_valid & lst_valid

            if not common_valid.any():
                print(f"ERROR: No overlapping valid pixels in {year}.")
                continue

            pm_data = pm_values[common_valid]
            lst_data = lst_values[common_valid]

            pm_stats = calculate_stats(pm_data)
            lst_stats = calculate_stats(lst_data)

            row = {
                "Year": year,
                "Valid_Overlapping_Pixels": int(common_valid.sum()),
            }

            for key, value in pm_stats.items():
                row[f"PM25_{key}"] = value

            for key, value in lst_stats.items():
                row[f"LST_Celsius_{key}"] = value

            results.append(row)

            print(
                f"{year}: PM2.5 mean = {pm_stats['Mean']:.3f}; "
                f"LST mean = {lst_stats['Mean']:.3f} °C; "
                f"common pixels = {common_valid.sum():,}"
            )

    if not results:
        print("No results were generated. Check the input files.")
        return

    df = pd.DataFrame(results)
    df.to_csv(OUTPUT_CSV, index=False)

    print("\n--- SUMMARY ---")
    print(f"Years processed: {len(df)}")
    print(f"CSV saved to: {OUTPUT_CSV}")
    print("\nFirst five rows:")
    print(df.head().to_string(index=False))


if __name__ == "__main__":
    main()
