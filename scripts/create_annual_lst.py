
from pathlib import Path
import re

import numpy as np
import rasterio


# Locate the project folders.
PROJECT_FOLDER = Path(__file__).resolve().parent.parent

INPUT_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST"
OUTPUT_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST_annual"

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)


def get_year(file_path):
    """Extract the year from a processed MODIS LST filename."""
    match = re.search(r"doy(\d{4})\d{3}", file_path.name)

    if match:
        return int(match.group(1))

    return None


def create_annual_average(year, raster_files):
    """Calculate an annual mean from valid eight-day LST rasters."""

    total = None
    count = None
    reference_profile = None

    for file_path in raster_files:
        with rasterio.open(file_path) as src:
            # Read the raster while masking its NoData pixels.
            data = src.read(1, masked=True).astype(np.float32)

            if total is None:
                total = np.zeros(data.shape, dtype=np.float64)
                count = np.zeros(data.shape, dtype=np.uint16)
                reference_profile = src.profile.copy()
            else:
                # All rasters must share the same grid.
                if (
                    data.shape != total.shape
                    or src.transform != reference_profile["transform"]
                    or src.crs != reference_profile["crs"]
                ):
                    raise ValueError(
                        f"Raster grid mismatch: {file_path.name}"
                    )

            values = data.filled(np.nan)
            valid = np.isfinite(values)

            total[valid] += values[valid]
            count[valid] += 1

    # Divide by the number of valid observations at each pixel.
    annual_mean = np.full(total.shape, -9999.0, dtype=np.float32)

    valid_pixels = count > 0
    annual_mean[valid_pixels] = (
        total[valid_pixels] / count[valid_pixels]
    ).astype(np.float32)

    # Save a compressed annual GeoTIFF.
    reference_profile.update(
        dtype="float32",
        count=1,
        nodata=-9999.0,
        compress="lzw"
    )

    output_path = OUTPUT_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"

    with rasterio.open(output_path, "w", **reference_profile) as dst:
        dst.write(annual_mean, 1)

    print(
        f"{year}: averaged {len(raster_files)} rasters -> "
        f"{output_path.name}"
    )


def main():
    """Create one annual LST mean raster for each available year."""

    files = sorted(INPUT_FOLDER.glob("LST_Celsius_doy*.tif"))

    if not files:
        print(f"No processed LST rasters found in {INPUT_FOLDER}")
        return

    files_by_year = {}

    for file_path in files:
        year = get_year(file_path)

        if year is not None:
            files_by_year.setdefault(year, []).append(file_path)

    for year in sorted(files_by_year):
        create_annual_average(year, files_by_year[year])

    print("\n--- ANNUAL LST SUMMARY ---")
    print(f"Input rasters: {len(files)}")
    print(f"Annual rasters created: {len(files_by_year)}")
    print(f"Output folder: {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
