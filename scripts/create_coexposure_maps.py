
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import rasterio
from rasterio.plot import plotting_extent


PROJECT_FOLDER = Path(__file__).resolve().parent.parent

PM25_FOLDER = (
    PROJECT_FOLDER / "data" / "processed" / "PM2.5_aligned_to_LST"
)
LST_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST_annual"

RASTER_OUTPUT = PROJECT_FOLDER / "outputs" / "coexposure_rasters"
MAP_OUTPUT = PROJECT_FOLDER / "outputs" / "maps"
TABLE_OUTPUT = PROJECT_FOLDER / "outputs" / "tables"

RASTER_OUTPUT.mkdir(parents=True, exist_ok=True)
MAP_OUTPUT.mkdir(parents=True, exist_ok=True)
TABLE_OUTPUT.mkdir(parents=True, exist_ok=True)

YEARS = range(2000, 2024)
MAP_YEARS = [2000, 2010, 2020, 2023]

PERCENTILE = 75
NODATA = 255


def read_raster(path):
    """Read a raster and identify valid pixels."""
    with rasterio.open(path) as src:
        values = src.read(1).astype(np.float32)
        valid = np.isfinite(values)

        if src.nodata is not None and np.isfinite(src.nodata):
            valid &= values != src.nodata

        profile = src.profile.copy()
        extent = plotting_extent(src)

    return values, valid, profile, extent


def analyze_year(year):
    """Identify pixels with jointly high PM2.5 and LST values."""
    pm_path = PM25_FOLDER / f"PM25_Aligned_to_LST_{year}.tif"
    lst_path = LST_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"

    if not pm_path.exists() or not lst_path.exists():
        print(f"ERROR: Missing input raster for {year}.")
        return None

    pm, pm_valid, pm_profile, _ = read_raster(pm_path)
    lst, lst_valid, lst_profile, extent = read_raster(lst_path)

    if (
        pm_profile["crs"] != lst_profile["crs"]
        or pm_profile["transform"] != lst_profile["transform"]
        or pm.shape != lst.shape
    ):
        print(f"ERROR: Grid mismatch for {year}.")
        return None

    common = pm_valid & lst_valid

    if not common.any():
        print(f"ERROR: No common valid pixels for {year}.")
        return None
    
    pm_threshold = np.percentile(pm[common], PERCENTILE)
    lst_threshold = np.percentile(lst[common], PERCENTILE)

    pm_high = pm >= pm_threshold
    lst_high = lst >= lst_threshold

    hotspot = np.full(pm.shape, NODATA, dtype=np.uint8)
    hotspot[common] = 0
    hotspot[common & pm_high & lst_high] = 1

    hotspot_count = int(np.sum(hotspot == 1))
    valid_count = int(common.sum())
    hotspot_percent = 100 * hotspot_count / valid_count

    output_path = RASTER_OUTPUT / f"Coexposure_Hotspots_{year}.tif"

    profile = lst_profile.copy()
    profile.update(
        driver="GTiff",
        dtype="uint8",
        count=1,
        nodata=NODATA,
        compress="lzw",
    )

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(hotspot, 1)
        dst.set_band_description(
            1, "1 = jointly high PM2.5 and LST; 0 = other valid pixels"
        )

    print(
        f"{year}: PM2.5 threshold = {pm_threshold:.3f} µg/m³; "
        f"LST threshold = {lst_threshold:.3f} °C; "
        f"hotspot pixels = {hotspot_count:,} "
        f"({hotspot_percent:.2f}% of common valid pixels)"
    )

    return {
        "Year": year,
        "PM25_75th_Percentile": pm_threshold,
        "LST_75th_Percentile_Celsius": lst_threshold,
        "Valid_Overlapping_Pixels": valid_count,
        "Joint_Hotspot_Pixels": hotspot_count,
        "Joint_Hotspot_Percent": hotspot_percent,
        "Raster_Path": str(output_path),
        "map_data": hotspot,
        "extent": extent,
    }


def create_map(result):
    """Save a map showing joint hotspots for one year."""
    year = result["Year"]
    hotspot = result["map_data"]
    extent = result["extent"]

    display = np.ma.masked_where(
        (hotspot == NODATA) | (hotspot == 0), hotspot
    )

    fig, ax = plt.subplots(figsize=(9, 7))

    background = np.ma.masked_where(
        hotspot == NODATA, np.zeros(hotspot.shape, dtype=np.uint8)
    )
    ax.imshow(
        background,
        extent=extent,
        origin="upper",
        cmap="Greys",
        vmin=0,
        vmax=1,
        interpolation="nearest",
    )

    ax.imshow(
        display,
        extent=extent,
        origin="upper",
        cmap="autumn",
        vmin=0,
        vmax=1,
        interpolation="nearest",
    )

    ax.set_title(
        f"Texas PM₂.₅–LST Joint Hotspots — {year}\n"
        f"Both variables at or above their annual 90th percentiles"
    )
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect("equal")

    fig.tight_layout()
    output_path = MAP_OUTPUT / f"Coexposure_Hotspots_{year}.png"
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved map: {output_path.name}")


def main():
    print("--- PM2.5–LST CO-EXPOSURE ANALYSIS ---")
    print(f"Joint hotspot definition: both variables >= {PERCENTILE}th percentile")
    print("Thresholds are calculated separately for each year.\n")

    results = []

    for year in YEARS:
        result = analyze_year(year)

        if result is not None:
            results.append(result)

            if year in MAP_YEARS:
                create_map(result)

    if not results:
        print("No results were generated.")
        return

    table_rows = [
        {key: value for key, value in result.items()
         if key not in ("map_data", "extent")}
        for result in results
    ]

    df = pd.DataFrame(table_rows)
    csv_path = TABLE_OUTPUT / "Coexposure_Annual_Summary_2000_2023.csv"
    df.to_csv(csv_path, index=False)

    print("\n--- CO-EXPOSURE SUMMARY ---")
    print(f"Years processed: {len(results)}")
    print(f"Summary CSV: {csv_path}")
    print("\nSelected columns:")
    print(
        df[
            [
                "Year",
                "PM25_75th_Percentile",
                "LST_75th_Percentile_Celsius",
                "Joint_Hotspot_Pixels",
                "Joint_Hotspot_Percent",
            ]
        ].to_string(index=False)
    )

    print("\n--- CO-EXPOSURE ANALYSIS COMPLETE ---")


if __name__ == "__main__":
    main()
