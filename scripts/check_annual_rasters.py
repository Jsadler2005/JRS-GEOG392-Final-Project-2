
from pathlib import Path

import rasterio


PROJECT_FOLDER = Path(__file__).resolve().parent.parent

LST_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST_annual"
PM25_FOLDER = PROJECT_FOLDER / "data" / "processed" / "PM2.5_annual"


def inspect_raster(path):
    """Print key spatial information about a raster."""

    with rasterio.open(path) as src:
        return {
            "file": path.name,
            "crs": str(src.crs),
            "width": src.width,
            "height": src.height,
            "pixel_size": src.res,
            "bounds": tuple(round(v, 5) for v in src.bounds),
            "transform": src.transform,
            "nodata": src.nodata,
        }


def main():
    """Check annual PM2.5 and LST files for 2000–2023."""

    print("--- CHECKING ANNUAL RASTER FILES ---")

    missing = []

    for year in range(2000, 2024):
        lst_path = LST_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"
        pm25_path = PM25_FOLDER / f"PM25_Texas_{year}.tif"

        if not lst_path.exists():
            missing.append(f"Missing LST: {year}")
        if not pm25_path.exists():
            missing.append(f"Missing PM2.5: {year}")

    if missing:
        print("\nMissing files:")
        for item in missing:
            print(item)
    else:
        print("All 24 annual LST and PM2.5 file pairs were found.")

    for year in [2000, 2010, 2023]:
        lst_path = LST_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"
        pm25_path = PM25_FOLDER / f"PM25_Texas_{year}.tif"

        if not lst_path.exists() or not pm25_path.exists():
            continue

        lst = inspect_raster(lst_path)
        pm25 = inspect_raster(pm25_path)

        print(f"\n--- {year} ---")

        for label, info in [("LST", lst), ("PM2.5", pm25)]:
            print(f"\n{label}: {info['file']}")
            print("  CRS:", info["crs"])
            print("  Dimensions:", info["width"], "x", info["height"])
            print("  Pixel size:", info["pixel_size"])
            print("  Bounds:", info["bounds"])
            print("  NoData:", info["nodata"])

        same_crs = lst["crs"] == pm25["crs"]
        same_grid = (
            same_crs
            and lst["width"] == pm25["width"]
            and lst["height"] == pm25["height"]
            and lst["transform"] == pm25["transform"]
        )

        print("\nSame CRS:", same_crs)
        print("Same exact grid:", same_grid)

    print("\n--- CHECK COMPLETE ---")


if __name__ == "__main__":
    main()
