
import os
import csv
import numpy as np
import rasterio


PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PM25_DIR = os.path.join(
    PROJECT_DIR,
    "data",
    "processed",
    "PM2.5_aligned_to_LST"
)

LST_DIR = os.path.join(
    PROJECT_DIR,
    "data",
    "processed",
    "LST_annual_corrected"
)

OUTPUT_DIR = os.path.join(
    PROJECT_DIR,
    "outputs",
    "tables"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)

OUTPUT_CSV = os.path.join(
    OUTPUT_DIR,
    "Annual_Environmental_Statistics_Corrected_2000_2023.csv"
)


YEARS = range(2000, 2024)


results = []

for year in YEARS:

    print(f"\nProcessing {year}...")

    pm25_path = os.path.join(
        PM25_DIR,
        f"PM25_Aligned_to_LST_{year}.tif"
    )

    lst_path = os.path.join(
        LST_DIR,
        f"LST_Annual_Mean_Celsius_{year}.tif"
    )

    if not os.path.exists(pm25_path):
        raise FileNotFoundError(f"Missing PM2.5 raster: {pm25_path}")

    if not os.path.exists(lst_path):
        raise FileNotFoundError(f"Missing LST raster: {lst_path}")

    with rasterio.open(pm25_path) as pm25_src, \
         rasterio.open(lst_path) as lst_src:

        if pm25_src.shape != lst_src.shape:
            raise ValueError(f"Raster dimensions do not match for {year}")

        if pm25_src.transform != lst_src.transform:
            raise ValueError(f"Raster transforms do not match for {year}")

        if pm25_src.crs != lst_src.crs:
            raise ValueError(f"Raster coordinate systems do not match for {year}")

        pm25 = pm25_src.read(1).astype("float32")
        lst = lst_src.read(1).astype("float32")

        valid = (
            np.isfinite(pm25)
            & np.isfinite(lst)
        )

        if pm25_src.nodata is not None:
            valid &= pm25 != pm25_src.nodata

        if lst_src.nodata is not None:
            valid &= lst != lst_src.nodata

        if not np.any(valid):
            raise ValueError(f"No overlapping valid pixels for {year}")

        pm25_values = pm25[valid]
        lst_values = lst[valid]

        pm25_75 = np.percentile(pm25_values, 75)
        lst_75 = np.percentile(lst_values, 75)

        row = {
            "Year": year,
            "Valid_Overlapping_Pixels": int(np.sum(valid)),

            "PM25_Mean_ug_m3": float(np.mean(pm25_values)),
            "PM25_Median_ug_m3": float(np.median(pm25_values)),
            "PM25_Min_ug_m3": float(np.min(pm25_values)),
            "PM25_Max_ug_m3": float(np.max(pm25_values)),
            "PM25_75th_Percentile_ug_m3": float(pm25_75),

            "LST_Mean_Celsius": float(np.mean(lst_values)),
            "LST_Median_Celsius": float(np.median(lst_values)),
            "LST_Min_Celsius": float(np.min(lst_values)),
            "LST_Max_Celsius": float(np.max(lst_values)),
            "LST_75th_Percentile_Celsius": float(lst_75)
        }

        results.append(row)

    print(f"  Valid overlapping pixels: {row['Valid_Overlapping_Pixels']:,}")
    print(f"  Mean PM2.5: {row['PM25_Mean_ug_m3']:.3f} µg/m³")
    print(f"  Mean LST: {row['LST_Mean_Celsius']:.3f} °C")


fieldnames = list(results[0].keys())

with open(OUTPUT_CSV, "w", newline="") as csvfile:

    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

    writer.writeheader()
    writer.writerows(results)


print("\n----------------------------------------")
print("CORRECTED ANNUAL STATISTICS COMPLETE!")
print("----------------------------------------")

print(f"Years processed: {len(results)}")
print(f"Output saved to:\n{OUTPUT_CSV}")
