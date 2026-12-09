#!/usr/bin/env python
# coding: utf-8

# In[1]:



from pathlib import Path
import re
import zipfile

import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import matplotlib.pyplot as plt

from rasterio.mask import mask
from rasterio.plot import plotting_extent
from shapely.geometry import mapping


# =====================================
# Project paths
# =====================================

# Locate the repository root based on the script location
REPO_ROOT = Path(__file__).resolve().parents[2]

# Input data directory
DATA_DIR = REPO_ROOT / "data"

# Original ACAG PM2.5 ZIP files
RAW_DIR = DATA_DIR / "ACAG_PM2.5 raw product"

# State boundary shapefile
BOUNDARY_PATH = (
    DATA_DIR
    / "boundaries"
    / "states"
    / "tl_2025_us_state.shp"
)

# Output directory for processed Texas PM2.5 GeoTIFFs
OUTPUT_DIR = DATA_DIR / "processed" / "PM25_Texas"

# Create output directory if needed
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Study period
YEARS = range(2000, 2024)


# =====================================
# Verify project paths
# =====================================

print("Repository root:", REPO_ROOT)
print("Raw data directory:", RAW_DIR)
print("Boundary:", BOUNDARY_PATH)
print("Output directory:", OUTPUT_DIR)


# =====================================
# Check input data availability
# =====================================

if not RAW_DIR.is_dir():
    raise FileNotFoundError(
        f"Raw PM2.5 data directory not found: {RAW_DIR}\n"
        "Please download the required datasets as described in README.md."
    )

if not BOUNDARY_PATH.is_file():
    raise FileNotFoundError(
        f"State boundary shapefile not found: {BOUNDARY_PATH}\n"
        "Please download the required boundary data."
    )

print("\nInput data check:")
print("Raw directory exists:", RAW_DIR.exists())
print("Boundary exists:", BOUNDARY_PATH.exists())
print("Output directory exists:", OUTPUT_DIR.exists())


# In[23]:


pattern = re.compile(
    r"^V5NA05\.HybridPM25\.x?NorthAmerica\."
    r"(\d{4})\d{3}-\d{7}\.asc\.zip$",
    re.IGNORECASE
)

year_to_zip = {}

for file in RAW_DIR.glob("*.zip"):

    match = pattern.match(file.name)

    if match:
        year = int(match.group(1))

        if year in YEARS:
            if year in year_to_zip:
                raise ValueError(f"Duplicate files for {year}")

            year_to_zip[year] = file

missing_years = sorted(
    set(YEARS) - set(year_to_zip)
)

print("ZIP files found:", len(year_to_zip))
print("Available years:", sorted(year_to_zip))
print("Missing years:", missing_years)

if missing_years:
    raise FileNotFoundError(
        f"Missing annual PM2.5 ZIP files: {missing_years}"
    )

# In[24]:


states = gpd.read_file(BOUNDARY_PATH)

texas = states.loc[
    states["STUSPS"] == "TX"
].copy()

if texas.empty:
    raise ValueError("Texas boundary not found.")

texas = texas.to_crs("EPSG:4326")

print("Texas CRS:", texas.crs)
print("Texas bounds:", texas.total_bounds)

fig, ax = plt.subplots(figsize=(8, 7))

texas.plot(
    ax=ax,
    facecolor="lightgray",
    edgecolor="black",
    linewidth=0.8
)

ax.set_title("Texas State Boundary")
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")

plt.show()

# In[25]:


records = []
failed_years = []

for year in YEARS:

    zip_path = year_to_zip[year]

    output_tif = (
        OUTPUT_DIR / f"PM25_Texas_{year}.tif"
    )

    print(f"\n===== Processing {year} =====")

    try:
        # ---------------------------------
        # 1. Find Annual ASC inside ZIP
        # ---------------------------------
        with zipfile.ZipFile(zip_path, "r") as z:

            asc_files = [
                name for name in z.namelist()
                if name.lower().endswith(".asc")
                and "/Annual/" in name.replace("\\", "/")
            ]

            if len(asc_files) != 1:
                raise ValueError(
                    f"Expected 1 Annual ASC, found {len(asc_files)}"
                )

            asc_name = asc_files[0]

        # ---------------------------------
        # 2. Read ASC directly from ZIP
        # ---------------------------------
        zip_uri = (
            f"/vsizip/{zip_path.as_posix()}/{asc_name}"
        )

        with rasterio.open(zip_uri) as src:

            if src.crs is None:
                raise ValueError("Source CRS is missing")

            # Reproject boundary to raster CRS
            texas_projected = texas.to_crs(src.crs)

            shapes = [
                mapping(geom)
                for geom in texas_projected.geometry
            ]

            # ---------------------------------
            # 3. Clip to Texas
            # ---------------------------------
            clipped, transform = mask(
                src,
                shapes,
                crop=True,
                filled=False
            )

            clipped_data = (
                clipped.astype("float32").filled(np.nan)
            )

            # ---------------------------------
            # 4. Validate data
            # ---------------------------------
            valid = clipped_data[
                np.isfinite(clipped_data)
            ]

            if valid.size == 0:
                raise ValueError(
                    "No valid pixels after clipping"
                )

            # ---------------------------------
            # 5. Save GeoTIFF
            # ---------------------------------
            profile = src.profile.copy()

            profile.update({
                "driver": "GTiff",
                "height": clipped_data.shape[1],
                "width": clipped_data.shape[2],
                "transform": transform,
                "dtype": "float32",
                "nodata": np.nan,
                "compress": "lzw"
            })

            with rasterio.open(
                output_tif,
                "w",
                **profile
            ) as dst:
                dst.write(clipped_data)

            # ---------------------------------
            # 6. Annual statistics
            # ---------------------------------
            records.append({
                "Year": year,
                "Mean_PM25": float(valid.mean()),
                "Min_PM25": float(valid.min()),
                "Max_PM25": float(valid.max()),
                "Std_PM25": float(valid.std()),
                "Valid_Pixels": int(valid.size),
                "CRS": str(src.crs),
                "Resolution": src.res[0]
            })

            print(f"Saved: {output_tif.name}")
            print(f"Mean PM2.5: {valid.mean():.3f} µg/m³")
            print(f"Valid pixels: {valid.size:,}")

    except Exception as e:

        failed_years.append(year)
        print(f"ERROR processing {year}: {e}")

print("\n===== PROCESSING COMPLETE =====")
print("Successful years:", len(records))
print("Failed years:", failed_years)

# In[26]:


summary_df = pd.DataFrame(records)

if summary_df.empty:
    raise ValueError("No PM2.5 rasters were processed successfully.")

summary_df = summary_df.sort_values("Year")

display(summary_df)

summary_path = (
    OUTPUT_DIR
    / "PM25_Texas_Annual_Summary_2000_2023.csv"
)

summary_df.to_csv(
    summary_path,
    index=False
)

print("Summary saved:", summary_path)

# In[27]:


raster_info = []

for year in YEARS:

    tif_path = OUTPUT_DIR / f"PM25_Texas_{year}.tif"

    if not tif_path.exists():
        print(f"Missing TIFF: {year}")
        continue

    with rasterio.open(tif_path) as src:

        raster_info.append({
            "Year": year,
            "CRS": str(src.crs),
            "Resolution": src.res,
            "Shape": src.shape,
            "Bounds": tuple(src.bounds),
            "Transform": tuple(src.transform)
        })

raster_df = pd.DataFrame(raster_info)

display(raster_df)

if len(raster_df) == 24:

    print("Same CRS:",
          raster_df["CRS"].nunique() == 1)

    print("Same resolution:",
          raster_df["Resolution"].nunique() == 1)

    print("Same shape:",
          raster_df["Shape"].nunique() == 1)

    print("Same bounds:",
          raster_df["Bounds"].nunique() == 1)

    print("Same transform:",
          raster_df["Transform"].nunique() == 1)

else:
    print(
        f"Only {len(raster_df)} of 24 TIFF files found."
    )

# In[28]:


year = 2023

tif_path = (
    OUTPUT_DIR / f"PM25_Texas_{year}.tif"
)

with rasterio.open(tif_path) as src:

    data = src.read(1, masked=True)

    fig, ax = plt.subplots(figsize=(10, 8))

    im = ax.imshow(
        data,
        extent=plotting_extent(src),
        origin="upper",
        cmap="YlOrRd",
        vmin=0,
        vmax=20
    )

    texas.to_crs(src.crs).boundary.plot(
        ax=ax,
        color="black",
        linewidth=0.6
    )

    fig.colorbar(
        im,
        ax=ax,
        label="Annual Mean PM2.5 (µg/m³)",
        shrink=0.75
    )

    ax.set_title(
        f"Texas Annual PM2.5 — {year}",
        fontsize=15
    )

    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")

    plt.show()
