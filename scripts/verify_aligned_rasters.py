
from pathlib import Path

import numpy as np
import rasterio

PROJECT_FOLDER = Path(__file__).resolve().parent.parent

PM25_FOLDER = (
    PROJECT_FOLDER / "data" / "processed" / "PM2.5_aligned_to_LST"
)
LST_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST_annual"

YEARS = range(2000, 2024)


def valid_pixels(dataset):
    """Return raster values and a mask of valid pixels."""
    values = dataset.read(1)
    valid = np.isfinite(values)

    if dataset.nodata is not None:
        if np.isfinite(dataset.nodata):
            valid &= values != dataset.nodata

    return values, valid


def main():
    print("--- VERIFYING ALIGNED RASTERS ---")

    successful = 0

    for year in YEARS:
        pm_path = PM25_FOLDER / f"PM25_Aligned_to_LST_{year}.tif"
        lst_path = LST_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"

        if not pm_path.exists() or not lst_path.exists():
            print(f"\n{year}: MISSING FILE")
            continue

        with rasterio.open(pm_path) as pm, rasterio.open(lst_path) as lst:
            same_grid = (
                pm.crs == lst.crs
                and pm.width == lst.width
                and pm.height == lst.height
                and pm.transform == lst.transform
            )

            pm_values, pm_valid = valid_pixels(pm)
            lst_values, lst_valid = valid_pixels(lst)

            overlap = pm_valid & lst_valid

            print(f"\n{year}:")
            print(f"  Same exact grid: {same_grid}")
            print(f"  PM2.5 valid pixels: {pm_valid.sum():,}")
            print(f"  LST valid pixels: {lst_valid.sum():,}")
            print(f"  Valid overlapping pixels: {overlap.sum():,}")

            if overlap.any():
                print(
                    "  PM2.5 mean at overlapping pixels: "
                    f"{pm_values[overlap].mean():.3f}"
                )
                print(
                    "  LST mean at overlapping pixels (Celsius): "
                    f"{lst_values[overlap].mean():.3f}"
                )
            else:
                print("  WARNING: No valid overlapping pixels!")

            if same_grid and overlap.any():
                successful += 1

    print("\n--- SUMMARY ---")
    print(f"Years with matching grids and valid overlap: {successful}/24")


if __name__ == "__main__":
    main()
