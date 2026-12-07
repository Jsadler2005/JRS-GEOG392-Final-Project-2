#!/usr/bin/env python
# coding: utf-8

# # Texas County-Level Population-Weighted PM₂.₅ Exposure (2000–2023)
# 
# This notebook uses existing annual PM₂.₅ and GHSL population rasters to calculate county-year population-weighted mean PM₂.₅ and generate annual county maps. Population preparation and distribution plots are excluded.
# 
# The population grid is the reference grid; PM₂.₅ is aligned using bilinear resampling. County membership is assigned by pixel center. Only valid nonnegative PM₂.₅ and population cells are included. The denominator is population in valid cells, not necessarily the entire county population.

# ## 1. Imports and paths

# In[2]:



import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import matplotlib.pyplot as plt
import os

from pathlib import Path
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize


# =====================================
# Project paths
# =====================================

# Locate the repository root based on the script location
REPO_ROOT = Path(__file__).resolve().parents[2]

# Define the input data directory
DATA_DIR = REPO_ROOT / "data"

# Annual PM2.5 concentration rasters
pm_dir = DATA_DIR / "processed" / "PM2.5_annual"

# Annual population rasters
pop_dir = DATA_DIR / "popluation" / "annual"

# County boundary shapefile
county_file = (
    DATA_DIR
    / "boundaries"
    / "tl_2025_us_county.zip"
)


# =====================================
# Output directories
# =====================================

# Output directory for county-level exposure tables
table_dir = REPO_ROOT / "outputs" / "tables"

# Output directory for annual county-level exposure maps
map_dir = (
    REPO_ROOT
    / "outputs"
    / "maps"
    / "County_Population_Weighted_PM25"
)

# Create output directories if needed
table_dir.mkdir(parents=True, exist_ok=True)
map_dir.mkdir(parents=True, exist_ok=True)

# Study period
years = range(2000, 2024)


# =====================================
# Verify project paths
# =====================================

print("Repository:", REPO_ROOT)
print("PM2.5 directory:", pm_dir)
print("Population directory:", pop_dir)
print("County boundary:", county_file)
print("Table directory:", table_dir)
print("Map directory:", map_dir)


# =====================================
# Check input data availability
# =====================================

if not pm_dir.is_dir():
    raise FileNotFoundError(
        f"Annual PM2.5 directory not found: {pm_dir}"
    )

if not pop_dir.is_dir():
    raise FileNotFoundError(
        f"Annual population directory not found: {pop_dir}"
    )

if not county_file.is_file():
    raise FileNotFoundError(
        f"County boundary file not found: {county_file}"
    )

print("\nAll required input paths exist.")



# ## 2. Load Texas county boundaries

# In[4]:


counties = gpd.read_file(county_file)

counties = counties.loc[
    counties["STATEFP"] == "48"
].copy()

counties["GEOID"] = counties["GEOID"].astype(str)

counties = counties.sort_values(
    "GEOID"
).reset_index(drop=True)

assert len(counties) == 254

print("Texas counties:", len(counties))

# ## 3. Calculate county-level weighted PM₂.₅
# 
# $$E_{c,t}=\frac{\sum_{i\in c} P_{i,t} C_{i,t}}{\sum_{i\in c}P_{i,t}}$$
# 
# The sums include only cells with valid population and PM₂.₅. Units are µg/m³.

# In[6]:


results = []

for year in years:

    print(f"Processing {year}...")

    pm_file = pm_dir / f"PM25_Texas_{year}.tif"
    pop_file = pop_dir / f"Population_Texas_{year}.tif"

    with rasterio.open(pm_file) as pm_src, \
         rasterio.open(pop_file) as pop_src:

        # Original population raster
        pop = pop_src.read(
            1, masked=True
        ).astype("float64").filled(np.nan)

        # Destination PM2.5 grid:
        # identical to population grid
        pm_aligned = np.full(
            pop.shape,
            np.nan,
            dtype="float32"
        )

        reproject(
            source=rasterio.band(pm_src, 1),
            destination=pm_aligned,
            src_transform=pm_src.transform,
            src_crs=pm_src.crs,
            src_nodata=pm_src.nodata,
            dst_transform=pop_src.transform,
            dst_crs=pop_src.crs,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
            init_dest_nodata=True
        )

        # County boundaries in population CRS
        counties_proj = counties.to_crs(
            pop_src.crs
        )

        # Rasterize county IDs
        shapes = [
            (geom, idx + 1)
            for idx, geom in enumerate(
                counties_proj.geometry
            )
        ]

        county_grid = rasterize(
            shapes,
            out_shape=pop.shape,
            transform=pop_src.transform,
            fill=0,
            dtype="int32",
            all_touched=False
        )

        # Valid PM2.5 and population cells
        valid = (
            (county_grid > 0)
            & np.isfinite(pm_aligned)
            & np.isfinite(pop)
            & (pm_aligned >= 0)
            & (pop >= 0)
        )

        county_ids = county_grid[valid]
        weights = pop[valid]
        weighted_pm = (
            pm_aligned[valid] * weights
        )

        # Population by county
        total_pop = np.bincount(
            county_ids,
            weights=weights,
            minlength=len(counties) + 1
        )

        # Sum of PM2.5 × population
        total_weighted_pm = np.bincount(
            county_ids,
            weights=weighted_pm,
            minlength=len(counties) + 1
        )

        # County-level weighted average
        for idx, county in enumerate(
            counties.itertuples(index=False),
            start=1
        ):

            population = total_pop[idx]

            exposure = (
                total_weighted_pm[idx] / population
                if population > 0
                else np.nan
            )

            results.append({
                "Year": year,
                "GEOID": county.GEOID,
                "County": county.NAME,
                "Population_Valid": population,
                "PM25_Population_Weighted": exposure
            })

# ## 4. Save CSV

# In[8]:



# Validate county-year results
assert len(exposure_df) == len(years) * len(counties)
assert not exposure_df.duplicated(["Year", "GEOID"]).any()

# Save county-level population-weighted PM2.5 exposure
csv_file = (
    table_dir /
    "Texas_County_PM25_Exposure_2000_2023.csv"
)

exposure_df.to_csv(csv_file, index=False)

# Check output results
print("CSV saved to:", csv_file)
print("Total records:", len(exposure_df))

exposure_df.head()


# ## 5. Common color scale for all years

# In[9]:


values = exposure_df[
    "PM25_Population_Weighted"
].dropna()

if values.empty:
    raise ValueError("No valid county exposure values.")
vmin = np.percentile(values, 2)
vmax = np.percentile(values, 98)

print(
    f"\nCommon color scale: "
    f"{vmin:.2f} – {vmax:.2f} µg/m³"
)

# ## 6. Generate 24 county-level maps

# In[10]:


for year in years:

    print(f"Mapping {year}...")

    year_df = exposure_df.loc[
        exposure_df["Year"] == year
    ]

    map_gdf = counties.merge(
        year_df,
        on="GEOID",
        how="left"
    )

    fig, ax = plt.subplots(
        figsize=(11, 8)
    )

    map_gdf.plot(
        column="PM25_Population_Weighted",
        ax=ax,
        cmap="YlOrRd",
        vmin=vmin,
        vmax=vmax,
        edgecolor="#555555",
        linewidth=0.15,
        legend=True,
        legend_kwds={
            "label":
            "Population-weighted PM2.5 (µg/m³)",
            "shrink": 0.75,
            "extend": "both"
        },
        missing_kwds={
            "color": "#dddddd",
            "label": "No data"
        }
    )

    ax.set_title(
        f"Texas County-Level Population-Weighted "
        f"PM2.5 ({year})",
        fontsize=15,
        fontweight="bold"
    )

    ax.set_axis_off()

    fig.tight_layout()

    output_file = (
        map_dir /
        f"Texas_County_PM25_Exposure_{year}.png"
    )

    fig.savefig(
        output_file,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

print("\nAll 24 county-level exposure maps completed!")
