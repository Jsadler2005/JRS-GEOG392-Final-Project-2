
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling


PROJECT_FOLDER = Path(__file__).resolve().parent.parent

PM25_FOLDER = PROJECT_FOLDER / "data" / "processed" / "PM2.5_annual"
LST_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST_annual"

OUTPUT_FOLDER = (
    PROJECT_FOLDER / "data" / "processed" / "PM2.5_aligned_to_LST"
)
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

YEARS = range(2000, 2024)
OUTPUT_NODATA = -9999.0


def align_raster(year):
    """Resample one annual PM2.5 raster onto the corresponding LST grid."""

    pm25_path = PM25_FOLDER / f"PM25_Texas_{year}.tif"
    lst_path = LST_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"
    output_path = OUTPUT_FOLDER / f"PM25_Aligned_to_LST_{year}.tif"

    if not pm25_path.exists():
        print(f"SKIPPED {year}: PM2.5 file not found.")
        return False

    if not lst_path.exists():
        print(f"SKIPPED {year}: LST reference file not found.")
        return False

    with rasterio.open(pm25_path) as src, rasterio.open(lst_path) as ref:
        source = src.read(1).astype(np.float32)

        valid = np.isfinite(source)

        if src.nodata is not None and np.isfinite(src.nodata):
            valid &= source != src.nodata

        source[~valid] = np.nan

        destination = np.full(
            (ref.height, ref.width),
            OUTPUT_NODATA,
            dtype=np.float32,
        )

        reproject(
            source=source,
            destination=destination,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=np.nan,
            dst_transform=ref.transform,
            dst_crs=ref.crs,
            dst_nodata=OUTPUT_NODATA,
            resampling=Resampling.bilinear,
            init_dest_nodata=True,
        )

        profile = ref.profile.copy()
        profile.update(
            driver="GTiff",
            dtype="float32",
            count=1,
            nodata=OUTPUT_NODATA,
            compress="lzw",
        )

        with rasterio.open(output_path, "w", **profile) as dst:
            dst.write(destination, 1)
            dst.set_band_description(1, "Aligned annual PM2.5")

    print(f"SUCCESS {year}: {output_path.name}")
    return True


def main():
    print("--- ALIGNING ANNUAL PM2.5 RASTERS TO THE LST GRID ---")
    print(f"Output folder: {OUTPUT_FOLDER}\n")

    successes = 0

    for year in YEARS:
        if align_raster(year):
            successes += 1

    print("\n--- ALIGNMENT SUMMARY ---")
    print(f"Successfully aligned: {successes} of {len(YEARS)} years")
    print("Original PM2.5 and LST files were not modified.")
    print("Output NoData value:", OUTPUT_NODATA)


if __name__ == "__main__":
    main()
