
from pathlib import Path

import numpy as np
import rasterio

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
PM25_FOLDER = PROJECT_FOLDER / "data" / "processed" / "PM2.5_annual"

YEARS_TO_CHECK = [2000, 2010, 2023]


def inspect_raster(year):
    """Inspect metadata and valid pixel values in one annual PM2.5 raster."""

    raster_path = PM25_FOLDER / f"PM25_Texas_{year}.tif"

    print(f"\n{'=' * 55}")
    print(f"YEAR: {year}")
    print(f"FILE: {raster_path.name}")
    print("=" * 55)

    if not raster_path.exists():
        print(f"ERROR: File not found: {raster_path}")
        return

    with rasterio.open(raster_path) as src:
        print(f"CRS: {src.crs}")
        print(f"Dimensions: {src.width} x {src.height}")
        print(f"Pixel size: {src.res}")
        print(f"Data type: {src.dtypes[0]}")
        print(f"NoData value: {src.nodata}")
        print(f"Band description: {src.descriptions[0]}")
        print(f"Band units: {src.units[0] if src.units else None}")
        print(f"Scale: {src.scales[0]}")
        print(f"Offset: {src.offsets[0]}")
        print(f"Dataset metadata: {src.tags()}")
        print(f"Band metadata: {src.tags(1)}")

        data = src.read(1, masked=True)
        values = np.asarray(data.compressed(), dtype=np.float64)

        values = values[np.isfinite(values)]

        print(f"Valid pixel count: {values.size:,}")
        print(f"Total pixel count: {src.width * src.height:,}")

        if values.size == 0:
            print("WARNING: No valid pixel values were found.")
            return

        print(f"Minimum: {values.min():.6f}")
        print(f"Maximum: {values.max():.6f}")
        print(f"Mean: {values.mean():.6f}")
        print(f"Median: {np.median(values):.6f}")
        print(f"5th percentile: {np.percentile(values, 5):.6f}")
        print(f"95th percentile: {np.percentile(values, 95):.6f}")


def main():
    for year in YEARS_TO_CHECK:
        inspect_raster(year)

    print("\nInspection complete. No files were modified.")


if __name__ == "__main__":
    main()
