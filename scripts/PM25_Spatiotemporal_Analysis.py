# -*- coding: utf-8 -*-
"""Analyze annual Texas PM2.5 spatial and temporal patterns, 2000–2023."""

from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from rasterio.warp import reproject, Resampling
from rasterio.features import geometry_mask
from matplotlib.colors import TwoSlopeNorm
from scipy.stats import linregress

# 1. Directories
REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"

PM_DIR = DATA_DIR / "processed" / "PM2.5_annual"

BOUNDARY_FILE = (
    DATA_DIR / "boundaries" / "states"
    / "tl_2025_us_state.shp"
)

OUTPUT_DIR = (
    REPO_ROOT / "outputs"
    / "PM2.5_spatiotemporal_analysis"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

YEARS = np.arange(2000, 2024)

# 2. Check input files
if not BOUNDARY_FILE.is_file():
    raise FileNotFoundError(BOUNDARY_FILE)
for year in YEARS:
    file = PM_DIR / f"PM25_Texas_{year}.tif"
    if not file.exists():
        raise FileNotFoundError(file)

print("All 24 annual PM2.5 rasters found.")

# 3. Inspect raster metadata
with rasterio.open(PM_DIR / "PM25_Texas_2000.tif") as src:
    print("CRS:", src.crs)
    print("Shape:", src.shape)
    print("Resolution:", src.res)
    print("Bounds:", src.bounds)
    print("NoData:", src.nodata)

# 4. Load Texas boundary
states = gpd.read_file(BOUNDARY_FILE)
texas = states[states["STUSPS"] == "TX"].copy()

if texas.empty:
    raise ValueError("Texas boundary not found in state shapefile.")

print("Texas boundary loaded.")
print("Output directory:", OUTPUT_DIR)



# ==========================================
# Align annual PM2.5 rasters
# ==========================================

reference_file = PM_DIR / "PM25_Texas_2000.tif"

with rasterio.open(reference_file) as ref:
    ref_profile = ref.profile.copy()
    ref_transform = ref.transform
    ref_crs = ref.crs
    ref_shape = ref.shape
    ref_bounds = ref.bounds

tx = texas.to_crs(ref_crs)

texas_mask = geometry_mask(
    tx.geometry,
    out_shape=ref_shape,
    transform=ref_transform,
    invert=True
)

annual_arrays = []
annual_records = []

for year in YEARS:

    file = PM_DIR / f"PM25_Texas_{year}.tif"

    aligned = np.full(
        ref_shape, np.nan, dtype=np.float32
    )

    with rasterio.open(file) as src:

        reproject(
            source=rasterio.band(src, 1),
            destination=aligned,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata,
            dst_transform=ref_transform,
            dst_crs=ref_crs,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear
        )

    aligned[~texas_mask] = np.nan
    aligned[~np.isfinite(aligned)] = np.nan

    annual_arrays.append(aligned)

    values = aligned[np.isfinite(aligned)]

    if values.size == 0:
        raise ValueError(f"No valid pixels in {year}")

    annual_records.append({
        "Year": year,
        "Mean": np.mean(values),
        "Median": np.median(values),
        "SD": np.std(values),
        "P10": np.percentile(values, 10),
        "P25": np.percentile(values, 25),
        "P75": np.percentile(values, 75),
        "P90": np.percentile(values, 90),
        "Valid_Pixels": len(values)
    })

    print(f"{year}: mean = {np.mean(values):.2f}")

pm_stack = np.stack(annual_arrays, axis=0)

summary = pd.DataFrame(annual_records)

summary.to_csv(
    OUTPUT_DIR / "Annual_PM25_Statistics.csv",
    index=False
)

print(summary.head().to_string(index=False))



fig, ax = plt.subplots(figsize=(10, 5.5))

x = summary["Year"].to_numpy()
y = summary["Mean"].to_numpy()

result = linregress(x, y)
trend = result.intercept + result.slope * x

ax.plot(
    x, y,
    color="#2166AC",
    marker="o",
    markersize=4,
    linewidth=2,
    label="Annual mean PM2.5"
)

ax.plot(
    x, trend,
    color="#B2182B",
    linestyle="--",
    linewidth=2,
    label="Linear trend"
)

ax.set_title(
    "Annual PM2.5 Concentration in Texas (2000–2023)",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel("Year")
ax.set_ylabel("PM2.5 (µg/m³)")

ax.text(
    0.02, 0.05,
    f"Slope = {result.slope:.3f} µg/m³/year\n"
    f"R² = {result.rvalue**2:.3f}",
    transform=ax.transAxes,
    fontsize=10,
    bbox=dict(facecolor="white", alpha=0.9)
)

ax.legend()
ax.grid(alpha=0.2)
fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "Figure1_Annual_PM25_Trend.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)



fig, ax = plt.subplots(figsize=(13, 5.5))

# Use precomputed quartiles for a compact boxplot
stats = []

for _, row in summary.iterrows():
    stats.append({
        "label": str(int(row["Year"])),
        "med": row["Median"],
        "q1": row["P25"],
        "q3": row["P75"],
        "whislo": row["P10"],
        "whishi": row["P90"],
        "fliers": []
    })

ax.bxp(
    stats,
    showfliers=False,
    patch_artist=True,
    boxprops=dict(facecolor="#9ECAE1"),
    medianprops=dict(color="#B2182B", linewidth=1.5),
    whiskerprops=dict(color="#555555")
)

ax.set_title(
    "Spatial Distribution of Annual PM2.5 in Texas",
    fontsize=14,
    fontweight="bold"
)

ax.set_xlabel("Year")
ax.set_ylabel("PM2.5 (µg/m³)")

plt.xticks(rotation=60)
ax.grid(axis="y", alpha=0.2)

fig.tight_layout()

fig.savefig(
    OUTPUT_DIR / "Figure2_Annual_PM25_Boxplot.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)



import warnings

# ==========================================
# 1. Calculate spatial statistics
# ==========================================

valid_count = np.sum(np.isfinite(pm_stack), axis=0)

with warnings.catch_warnings():
    warnings.simplefilter("ignore", RuntimeWarning)

    mean_map = np.nanmean(pm_stack, axis=0)
    sd_map = np.nanstd(pm_stack, axis=0)

mean_map[valid_count == 0] = np.nan
sd_map[valid_count < 2] = np.nan

# Difference: 2023 minus 2000
change_map = pm_stack[-1] - pm_stack[0]

# ==========================================
# 2. Pixel-level linear trend
# ==========================================

# Center time to improve numerical stability
time = YEARS.astype(float) - YEARS.mean()

valid = np.isfinite(pm_stack)

n = valid.sum(axis=0)

x = time[:, None, None]
y = np.where(valid, pm_stack, 0.0)

sum_x = np.sum(np.where(valid, x, 0), axis=0)
sum_y = np.sum(y, axis=0)

sum_xx = np.sum(
    np.where(valid, x*x, 0), axis=0
)

sum_xy = np.sum(x*y, axis=0)

denominator = n*sum_xx - sum_x**2

trend_map = np.full(
    ref_shape, np.nan, dtype=np.float32
)

good = (n >= 18) & (denominator > 0)

trend_map[good] = (
    (n[good]*sum_xy[good]
     - sum_x[good]*sum_y[good])
    / denominator[good]
)

# ==========================================
# 3. Common map plotting function
# ==========================================

def plot_texas_map(
    array, title, filename,
    cmap="viridis",
    vmin=None, vmax=None,
    diverging=False,
    colorbar_label="PM2.5 (µg/m³)"
):

    fig, ax = plt.subplots(figsize=(10, 7))

    bounds = [
        ref_bounds.left,
        ref_bounds.right,
        ref_bounds.bottom,
        ref_bounds.top
    ]

    plot_data = np.ma.masked_invalid(array)

    if diverging:
        max_abs = np.nanmax(np.abs(array))
        if not np.isfinite(max_abs) or max_abs <= 0:
            raise ValueError("Invalid diverging color scale.")
        norm = TwoSlopeNorm(
            vmin=-max_abs,
            vcenter=0,
            vmax=max_abs
        )
    else:
        norm = None

    im = ax.imshow(
        plot_data,
        extent=bounds,
        origin="upper",
        cmap=cmap,
        vmin=None if diverging else vmin,
        vmax=None if diverging else vmax,
        norm=norm,
        interpolation="nearest"
    )

    tx.boundary.plot(
        ax=ax,
        edgecolor="black",
        linewidth=0.9
    )

    xmin, ymin, xmax, ymax = tx.total_bounds

    pad_x = (xmax - xmin) * 0.05
    pad_y = (ymax - ymin) * 0.05

    ax.set_xlim(xmin-pad_x, xmax+pad_x)
    ax.set_ylim(ymin-pad_y, ymax+pad_y)

    if ref_crs.is_geographic:
        mid_lat = (ymin+ymax)/2
        ax.set_aspect(
            1 / np.cos(np.deg2rad(mid_lat))
        )
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
    else:
        ax.set_aspect("equal")
        ax.set_xlabel("X (projected units)")
        ax.set_ylabel("Y (projected units)")

    ax.set_title(
        title,
        fontsize=14,
        fontweight="bold",
        pad=12
    )

    cbar = fig.colorbar(
        im, ax=ax,
        shrink=0.75,
        pad=0.03
    )

    cbar.set_label(colorbar_label)

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / filename,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)


# ==========================================
# 4. Generate four maps
# ==========================================

plot_texas_map(
    mean_map,
    "Mean PM2.5 Concentration (2000–2023)",
    "Figure3_Mean_PM25_Map.png",
    cmap="YlOrRd",
    colorbar_label="Mean PM2.5 (µg/m³)"
)

plot_texas_map(
    sd_map,
    "Interannual PM2.5 Variability (2000–2023)",
    "Figure4_PM25_SD_Map.png",
    cmap="viridis",
    colorbar_label="Standard deviation (µg/m³)"
)

plot_texas_map(
    change_map,
    "PM2.5 Change: 2023 Minus 2000",
    "Figure5_PM25_Change_Map.png",
    cmap="RdBu_r",
    diverging=True,
    colorbar_label="Change in PM2.5 (µg/m³)"
)

plot_texas_map(
    trend_map,
    "Annual PM2.5 Trend (2000–2023)",
    "Figure6_PM25_Trend_Map.png",
    cmap="RdBu_r",
    diverging=True,
    colorbar_label="Trend (µg/m³/year)"
)



def plot_change_map(
    array,
    title,
    filename,
    colorbar_label,
    percentile=98
):
    # Valid pixel values
    values = array[np.isfinite(array)]

    if values.size == 0:
        raise ValueError("No valid raster values.")

    # Symmetric color range around zero
    limit = np.percentile(
        np.abs(values), percentile
    )

    if limit <= 0:
        raise ValueError("Color scale limit must be positive.")

    norm = TwoSlopeNorm(
        vmin=-limit,
        vcenter=0,
        vmax=limit
    )

    fig, ax = plt.subplots(figsize=(10, 7))

    im = ax.imshow(
        np.ma.masked_invalid(array),
        extent=[
            ref_bounds.left,
            ref_bounds.right,
            ref_bounds.bottom,
            ref_bounds.top
        ],
        origin="upper",
        cmap="RdBu_r",
        norm=norm,
        interpolation="nearest"
    )

    tx.boundary.plot(
        ax=ax,
        edgecolor="black",
        linewidth=0.9
    )

    xmin, ymin, xmax, ymax = tx.total_bounds

    pad_x = (xmax - xmin) * 0.05
    pad_y = (ymax - ymin) * 0.05

    ax.set_xlim(xmin - pad_x, xmax + pad_x)
    ax.set_ylim(ymin - pad_y, ymax + pad_y)

    if ref_crs.is_geographic:
        mid_lat = (ymin + ymax) / 2
        ax.set_aspect(
            1 / np.cos(np.deg2rad(mid_lat))
        )
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
    else:
        ax.set_aspect("equal")
        ax.set_xlabel("X (projected units)")
        ax.set_ylabel("Y (projected units)")

    ax.set_title(
        title,
        fontsize=14,
        fontweight="bold"
    )

    cbar = fig.colorbar(
        im,
        ax=ax,
        shrink=0.75,
        extend="both"
    )

    cbar.set_label(colorbar_label)

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / filename,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print(f"Saved: {filename}")
    print(f"Color scale: {-limit:.3f} to {limit:.3f}")



# Figure 5: PM2.5 change between 2000 and 2023
plot_change_map(
    change_map,
    "PM2.5 Change: 2023 Minus 2000",
    "Figure5_PM25_Change_Map_Improved.png",
    "Change in PM2.5 (µg/m³)",
    percentile=98
)

# Figure 6: Pixel-level linear trend
plot_change_map(
    trend_map,
    "Annual PM2.5 Trend (2000–2023)",
    "Figure6_PM25_Trend_Map_Improved.png",
    "Trend (µg/m³/year)",
    percentile=98
)
