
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
OUTPUT_FOLDER = PROJECT_FOLDER / "outputs" / "maps"
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

YEARS = [2000, 2010, 2020, 2023]


def read_raster(path):
    """Read a raster and mask invalid or NoData pixels."""
    with rasterio.open(path) as src:
        data = src.read(1).astype(np.float32)
        extent = plotting_extent(src)

        valid = np.isfinite(data)

        if src.nodata is not None and np.isfinite(src.nodata):
            valid &= data != src.nodata

        data[~valid] = np.nan

    return data, extent


def shared_limits(rasters):
    """Calculate shared 2nd and 98th percentile color limits."""
    valid_arrays = [
        data[np.isfinite(data)]
        for data, _ in rasters.values()
        if np.isfinite(data).any()
    ]

    if not valid_arrays:
        raise ValueError("No valid raster values were found.")

    all_values = np.concatenate(valid_arrays)
    return tuple(np.percentile(all_values, [2, 98]))


def create_map(data, extent, year, title, units, output_path, limits):
    """Create and save a map using shared color limits."""
    if not np.isfinite(data).any():
        print(f"WARNING: No valid data for {title}, {year}.")
        return

    vmin, vmax = limits

    fig, ax = plt.subplots(figsize=(9, 7))

    image = ax.imshow(
        data,
        extent=extent,
        origin="upper",
        cmap="viridis",
        vmin=vmin,
        vmax=vmax,
        interpolation="nearest",
    )

    colorbar = fig.colorbar(image, ax=ax, shrink=0.8)
    colorbar.set_label(units)

    ax.set_title(f"Texas {title} — {year}")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect("equal")

    fig.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Saved: {output_path.name}")


def main():
    print("--- CREATING COMPARABLE ANNUAL MAPS ---")

    pm_rasters = {}
    lst_rasters = {}

    for year in YEARS:
        pm_path = PM25_FOLDER / f"PM25_Aligned_to_LST_{year}.tif"
        lst_path = LST_FOLDER / f"LST_Annual_Mean_Celsius_{year}.tif"

        if not pm_path.exists() or not lst_path.exists():
            print(f"WARNING: Missing input raster for {year}.")
            continue

        pm_rasters[year] = read_raster(pm_path)
        lst_rasters[year] = read_raster(lst_path)

    if not pm_rasters or not lst_rasters:
        print("ERROR: No annual raster pairs were found.")
        return

    pm_limits = shared_limits(pm_rasters)
    lst_limits = shared_limits(lst_rasters)

    print(f"PM2.5 shared color limits: {pm_limits}")
    print(f"LST shared color limits: {lst_limits}")

    for year in YEARS:
        if year not in pm_rasters or year not in lst_rasters:
            continue

        pm_data, pm_extent = pm_rasters[year]
        lst_data, lst_extent = lst_rasters[year]

        create_map(
            pm_data,
            pm_extent,
            year,
            "PM2.5 Concentration",
            r"PM$_{2.5}$ ($\mu g/m^3$)",
            OUTPUT_FOLDER / f"PM25_Texas_{year}.png",
            pm_limits,
        )

        create_map(
            lst_data,
            lst_extent,
            year,
            "Land Surface Temperature",
            "Temperature (°C)",
            OUTPUT_FOLDER / f"LST_Texas_{year}.png",
            lst_limits,
        )

    print("\n--- MAP CREATION COMPLETE ---")
    print(f"Maps folder: {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()

