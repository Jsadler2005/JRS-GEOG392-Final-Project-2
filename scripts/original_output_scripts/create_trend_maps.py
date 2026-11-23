
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import rasterio
from rasterio.plot import plotting_extent


PROJECT_FOLDER = Path(__file__).resolve().parent.parent

PM25_FOLDER = (
    PROJECT_FOLDER / "data" / "processed" / "PM2.5_aligned_to_LST"
)
LST_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST_annual"

RASTER_OUTPUT = PROJECT_FOLDER / "outputs" / "trend_rasters"
MAP_OUTPUT = PROJECT_FOLDER / "outputs" / "maps"

RASTER_OUTPUT.mkdir(parents=True, exist_ok=True)
MAP_OUTPUT.mkdir(parents=True, exist_ok=True)

YEARS = list(range(2000, 2024))
MIN_OBSERVATIONS = 18
NODATA = -9999.0


def read_values(path):
    """Read a raster and return its values and valid-data mask."""
    with rasterio.open(path) as src:
        values = src.read(1).astype(np.float64)
        valid = np.isfinite(values)

        if src.nodata is not None and np.isfinite(src.nodata):
            valid &= values != src.nodata

    return values, valid


def calculate_pixel_trend(folder, filename_template, variable_name):
    """Calculate per-pixel linear change per year using valid observations."""
    first_path = folder / filename_template.format(year=YEARS[0])

    with rasterio.open(first_path) as reference:
        profile = reference.profile.copy()
        height = reference.height
        width = reference.width

    count = np.zeros((height, width), dtype=np.uint16)
    sum_x = np.zeros((height, width), dtype=np.float64)
    sum_y = np.zeros((height, width), dtype=np.float64)
    sum_xx = np.zeros((height, width), dtype=np.float64)
    sum_xy = np.zeros((height, width), dtype=np.float64)

    print(f"\nCalculating {variable_name} trends...")

    for year in YEARS:
        path = folder / filename_template.format(year=year)

        if not path.exists():
            print(f"ERROR: Missing file: {path.name}")
            return None, None

        with rasterio.open(path) as src:
            if (
                src.crs != profile["crs"]
                or src.width != width
                or src.height != height
                or src.transform != profile["transform"]
            ):
                print(f"ERROR: Grid mismatch in {path.name}")
                return None, None

            values = src.read(1).astype(np.float64)
            valid = np.isfinite(values)

            if src.nodata is not None and np.isfinite(src.nodata):
                valid &= values != src.nodata

        x = float(year - YEARS[0])

        count += valid.astype(np.uint16)
        sum_x += valid * x
        sum_y += np.where(valid, values, 0.0)
        sum_xx += valid * x * x
        sum_xy += np.where(valid, values * x, 0.0)

        print(f"  Read {year}")

    denominator = count * sum_xx - sum_x * sum_x

    eligible = (count >= MIN_OBSERVATIONS) & (denominator > 0)

    trend = np.full((height, width), NODATA, dtype=np.float32)

    slope = np.zeros((height, width), dtype=np.float64)
    slope[eligible] = (
        count[eligible] * sum_xy[eligible]
        - sum_x[eligible] * sum_y[eligible]
    ) / denominator[eligible]

    trend[eligible] = slope[eligible].astype(np.float32)

    profile.update(
        driver="GTiff",
        dtype="float32",
        count=1,
        nodata=NODATA,
        compress="lzw",
    )

    output_path = RASTER_OUTPUT / f"{variable_name}_Trend_2000_2023.tif"

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(trend, 1)
        dst.set_band_description(1, f"{variable_name} linear trend per year")

    print(f"Saved trend raster: {output_path}")

    with rasterio.open(first_path) as src:
        extent = plotting_extent(src)

    return trend, extent


def create_trend_map(trend, extent, title, units, output_path):
    """Create a diverging map centered on zero change."""
    valid = np.isfinite(trend) & (trend != NODATA)
    values = trend[valid]

    if values.size == 0:
        print(f"WARNING: No valid trends for {title}")
        return

    limit = np.percentile(np.abs(values), 98)

    if limit == 0:
        limit = 1e-6

    fig, ax = plt.subplots(figsize=(9, 7))

    image = ax.imshow(
        np.ma.masked_where(~valid, trend),
        extent=extent,
        origin="upper",
        cmap="RdBu_r",
        vmin=-limit,
        vmax=limit,
        interpolation="nearest",
    )

    colorbar = fig.colorbar(image, ax=ax, shrink=0.8)
    colorbar.set_label(units)

    ax.set_title(title)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect("equal")

    fig.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved trend map: {output_path.name}")
    print(f"  Display range: {-limit:.5f} to {limit:.5f} {units}")


def main():
    print("--- LONG-TERM TREND ANALYSIS: 2000–2023 ---")
    print(f"Minimum valid annual observations: {MIN_OBSERVATIONS}")

    pm_trend, pm_extent = calculate_pixel_trend(
        PM25_FOLDER,
        "PM25_Aligned_to_LST_{year}.tif",
        "PM25",
    )

    lst_trend, lst_extent = calculate_pixel_trend(
        LST_FOLDER,
        "LST_Annual_Mean_Celsius_{year}.tif",
        "LST",
    )

    if pm_trend is None or lst_trend is None:
        print("\nTrend analysis stopped because an input check failed.")
        return

    create_trend_map(
        pm_trend,
        pm_extent,
        "Texas PM2.5 Linear Trend (2000–2023)",
        r"Change ($\mu g/m^3$ per year)",
        MAP_OUTPUT / "PM25_Trend_2000_2023.png",
    )

    create_trend_map(
        lst_trend,
        lst_extent,
        "Texas Land Surface Temperature Linear Trend (2000–2023)",
        "Change (°C per year)",
        MAP_OUTPUT / "LST_Trend_2000_2023.png",
    )

    print("\n--- TREND ANALYSIS COMPLETE ---")
    print(f"Trend rasters: {RASTER_OUTPUT}")
    print(f"Trend maps: {MAP_OUTPUT}")


if __name__ == "__main__":
    main()
