
from pathlib import Path
import csv
import numpy as np
import rasterio


folder = Path("data/processed/LST_annual_corrected")
output_folder = Path("outputs/tables")
output_folder.mkdir(parents=True, exist_ok=True)

summary_path = output_folder / "LST_Corrected_Coverage_Summary.csv"


results = []

for year in range(2000, 2024):

    lst_path = folder / f"LST_Annual_Mean_Celsius_{year}.tif"
    count_path = folder / f"LST_Valid_Composite_Count_{year}.tif"

    if not lst_path.exists() or not count_path.exists():
        print(f"WARNING: Missing output for {year}")
        continue

    with rasterio.open(lst_path) as lst_src, \
         rasterio.open(count_path) as count_src:

        lst = lst_src.read(1)
        counts = count_src.read(1)

        if (
            lst_src.shape != count_src.shape
            or lst_src.transform != count_src.transform
            or lst_src.crs != count_src.crs
        ):
            print(f"WARNING: Grid mismatch in {year}")
            continue

        valid = np.isfinite(lst) & (lst != lst_src.nodata)

        columns = np.arange(lst_src.width)
        longitudes = (
            lst_src.transform.c
            + (columns + 0.5) * lst_src.transform.a
        )

        west_columns = longitudes < -103
        east_columns = longitudes >= -103

        west_valid = valid[:, west_columns]
        east_valid = valid[:, east_columns]

        valid_counts = counts[valid]

        results.append({
            "Year": year,
            "Valid_Annual_Pixels": int(valid.sum()),
            "Western_Valid_Pixels": int(west_valid.sum()),
            "Eastern_Valid_Pixels": int(east_valid.sum()),
            "Average_Valid_Composites": round(
                float(valid_counts.mean()), 2
            ),
            "Minimum_Valid_Composites": int(valid_counts.min()),
            "Maximum_Valid_Composites": int(valid_counts.max()),
            "Minimum_LST_Celsius": round(
                float(lst[valid].min()), 2
            ),
            "Maximum_LST_Celsius": round(
                float(lst[valid].max()), 2
            )
        })


if len(results) != 24:
    print(
        f"\nWARNING: Expected 24 years, but verified "
        f"{len(results)}."
    )

if results:
    with open(summary_path, "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 65)
    print("CORRECTED LST DATASET VERIFICATION")
    print("=" * 65)

    for row in results:
        print(
            f"{row['Year']}: "
            f"{row['Valid_Annual_Pixels']:,} valid pixels | "
            f"West: {row['Western_Valid_Pixels']:,} | "
            f"East: {row['Eastern_Valid_Pixels']:,} | "
            f"Average observations: "
            f"{row['Average_Valid_Composites']}"
        )

    print("\nSummary saved to:")
    print(summary_path)

    print("\nVerification script finished.")
else:
    print("No annual rasters were successfully verified.")
