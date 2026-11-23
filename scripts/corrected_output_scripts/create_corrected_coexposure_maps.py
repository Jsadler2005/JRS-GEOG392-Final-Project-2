
from pathlib import Path
import csv
import numpy as np
import rasterio
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm


pm25_folder = Path("data/processed/PM2.5_aligned_to_LST")
lst_folder = Path("data/processed/LST_annual_corrected")

raster_output_folder = Path("outputs/coexposure_rasters/corrected")
map_output_folder = Path("outputs/maps/corrected_coexposure")
table_output_folder = Path("outputs/tables")

raster_output_folder.mkdir(parents=True, exist_ok=True)
map_output_folder.mkdir(parents=True, exist_ok=True)
table_output_folder.mkdir(parents=True, exist_ok=True)

years = range(2000, 2024)
percentile = 75

map_years = [2000, 2010, 2020, 2023]

summary_path = (
    table_output_folder /
    "Corrected_Coexposure_Annual_Summary_2000_2023.csv"
)


summary = []

for year in years:

    print("\n" + "=" * 55)
    print(f"PROCESSING CO-EXPOSURE: {year}")
    print("=" * 55)

    pm25_path = (
        pm25_folder /
        f"PM25_Aligned_to_LST_{year}.tif"
    )

    lst_path = (
        lst_folder /
        f"LST_Annual_Mean_Celsius_{year}.tif"
    )

    if not pm25_path.exists():
        raise FileNotFoundError(pm25_path)

    if not lst_path.exists():
        raise FileNotFoundError(lst_path)


    with rasterio.open(pm25_path) as pm_src, \
         rasterio.open(lst_path) as lst_src:

        if (
            pm_src.shape != lst_src.shape
            or pm_src.transform != lst_src.transform
            or pm_src.crs != lst_src.crs
        ):
            raise RuntimeError(
                f"PM2.5 and LST grids do not match in {year}."
            )

        pm25 = pm_src.read(1).astype(np.float32)
        lst = lst_src.read(1).astype(np.float32)

        pm_nodata = pm_src.nodata
        lst_nodata = lst_src.nodata

        profile = lst_src.profile.copy()
        bounds = lst_src.bounds


    valid = (
        np.isfinite(pm25)
        & np.isfinite(lst)
    )

    if pm_nodata is not None:
        valid &= pm25 != pm_nodata

    if lst_nodata is not None:
        valid &= lst != lst_nodata

    if valid.sum() == 0:
        raise RuntimeError(
            f"No overlapping valid pixels in {year}."
        )


    pm25_threshold = np.percentile(
        pm25[valid], percentile
    )

    lst_threshold = np.percentile(
        lst[valid], percentile
    )


    pm25_high = pm25 >= pm25_threshold
    lst_high = lst >= lst_threshold

    hotspots = valid & pm25_high & lst_high

    hotspot_count = int(hotspots.sum())
    valid_count = int(valid.sum())

    hotspot_percent = (
        hotspot_count / valid_count
    ) * 100


    output_array = np.full(
        pm25.shape,
        -9999,
        dtype=np.float32
    )

    output_array[valid] = 0
    output_array[hotspots] = 1

    output_path = (
        raster_output_folder /
        f"Corrected_Coexposure_Hotspots_{year}.tif"
    )

    profile.update(
        dtype="float32",
        count=1,
        nodata=-9999,
        compress="lzw"
    )

    with rasterio.open(
        output_path, "w", **profile
    ) as dst:
        dst.write(output_array, 1)


    summary.append({
        "Year": year,
        "Percentile_Threshold": percentile,
        "PM25_Threshold_ug_m3": round(
            float(pm25_threshold), 4
        ),
        "LST_Threshold_Celsius": round(
            float(lst_threshold), 4
        ),
        "Valid_Overlapping_Pixels": valid_count,
        "Coexposure_Hotspot_Pixels": hotspot_count,
        "Coexposure_Hotspot_Percent": round(
            float(hotspot_percent), 4
        )
    })

    print(f"PM2.5 threshold: {pm25_threshold:.4f} µg/m³")
    print(f"LST threshold: {lst_threshold:.4f} °C")
    print(f"Valid overlapping pixels: {valid_count:,}")
    print(f"Co-exposure hotspot pixels: {hotspot_count:,}")
    print(f"Hotspot percentage: {hotspot_percent:.2f}%")
    print(f"Saved: {output_path}")


    if year in map_years:

        map_data = np.ma.masked_where(
            ~valid, output_array
        )

        cmap = ListedColormap([
            "#f0f0f0",  
            "#c0392b"   
        ])

        norm = BoundaryNorm(
            [-0.5, 0.5, 1.5],
            cmap.N
        )

        plt.figure(figsize=(10, 8))

        image = plt.imshow(
            map_data,
            extent=[
                bounds.left,
                bounds.right,
                bounds.bottom,
                bounds.top
            ],
            origin="upper",
            cmap=cmap,
            norm=norm
        )

        colorbar = plt.colorbar(
            image,
            ticks=[0, 1]
        )

        colorbar.ax.set_yticklabels([
            "Not a joint hotspot",
            "Both within 75th percentile"
        ])

        plt.title(
            f"Texas PM2.5–LST Co-Exposure Hotspots - {year}\n"
            f"Annual 75th-Percentile Threshold"
        )

        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.tight_layout()

        map_path = (
            map_output_folder /
            f"Corrected_Coexposure_Hotspots_{year}.png"
        )

        plt.savefig(map_path, dpi=300)
        plt.close()

        print(f"Map saved: {map_path}")


with open(summary_path, "w", newline="") as file:

    writer = csv.DictWriter(
        file,
        fieldnames=summary[0].keys()
    )

    writer.writeheader()
    writer.writerows(summary)

print("\n" + "=" * 55)
print("CORRECTED CO-EXPOSURE PROCESSING COMPLETE")
print("=" * 55)

print(f"Years processed: {len(summary)}")
print(f"Percentile threshold: {percentile}th")
print(f"Summary CSV: {summary_path}")
print(f"Corrected rasters: {raster_output_folder}")
print(f"Corrected maps: {map_output_folder}")
