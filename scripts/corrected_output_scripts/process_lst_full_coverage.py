
from pathlib import Path
import re
import numpy as np
import rasterio


input_folder = Path("data/raw/LST/temperature_west")

output_folder = Path("data/processed/LST_annual_corrected")
output_folder.mkdir(parents=True, exist_ok=True)


temperature_files = sorted(
    input_folder.glob("*LST_Day_1km*.tif")
)

print(f"Temperature files found: {len(temperature_files)}")

if not temperature_files:
    raise FileNotFoundError(
        f"No temperature GeoTIFFs found in {input_folder}"
    )

pattern = re.compile(r"doy(\d{4})(\d{3})")

files_by_year = {}

missing_qc = []
unrecognized_names = []

for temp_path in temperature_files:

    match = pattern.search(temp_path.name)

    if not match:
        unrecognized_names.append(temp_path.name)
        continue

    year = int(match.group(1))

    qc_name = temp_path.name.replace(
        "LST_Day_1km", "QC_Day"
    )

    qc_path = input_folder / qc_name

    if not qc_path.exists():
        missing_qc.append((temp_path.name, qc_name))
        continue

    files_by_year.setdefault(year, []).append(
        (temp_path, qc_path)
    )

if unrecognized_names:
    print("\nFiles with unrecognized dates:")
    for name in unrecognized_names[:10]:
        print(name)
    raise RuntimeError("Some filenames could not be recognized.")

if missing_qc:
    print("\nMissing matching QC files:")
    for temp_name, qc_name in missing_qc[:10]:
        print(f"Temperature: {temp_name}")
        print(f"Expected QC: {qc_name}")
    raise RuntimeError(
        f"{len(missing_qc)} temperature files are missing QC matches. "
        "Fix these before processing."
    )

years = sorted(files_by_year)

print(f"\nYears found: {years[0]}–{years[-1]}")
print(f"Number of years: {len(years)}")

for year in years:
    print(f"{year}: {len(files_by_year[year])} matched pairs")

if years != list(range(2000, 2024)):
    raise RuntimeError(
        "The input does not contain every year from 2000 through 2023."
    )


for year in years:

    yearly_files = sorted(files_by_year[year])

    print("\n" + "=" * 55)
    print(f"PROCESSING {year}")
    print("=" * 55)

    sum_array = None
    count_array = None
    output_profile = None

    for i, (temp_path, qc_path) in enumerate(
        yearly_files, start=1
    ):

        with rasterio.open(temp_path) as temp_src, \
             rasterio.open(qc_path) as qc_src:

            if (
                temp_src.shape != qc_src.shape
                or temp_src.transform != qc_src.transform
                or temp_src.crs != qc_src.crs
            ):
                raise RuntimeError(
                    f"Temperature/QC grids do not match:\n"
                    f"{temp_path.name}\n{qc_path.name}"
                )

            raw_temp = temp_src.read(1)
            quality = qc_src.read(1)

            if sum_array is None:
                sum_array = np.zeros(
                    raw_temp.shape, dtype=np.float64
                )

                count_array = np.zeros(
                    raw_temp.shape, dtype=np.uint16
                )

                output_profile = temp_src.profile.copy()

            elif raw_temp.shape != sum_array.shape:
                raise RuntimeError(
                    f"Raster dimensions changed: {temp_path.name}"
                )

            valid_temp = (
                (raw_temp >= 7500)
                & (raw_temp <= 65500)
            )

            mandatory_qa = quality & 0b11
            data_quality = (quality >> 2) & 0b11
            emissivity_error = (quality >> 4) & 0b11
            lst_error = (quality >> 6) & 0b11

            good_quality = (
                valid_temp
                & (mandatory_qa <= 1)
                & (data_quality == 0)
                & (emissivity_error <= 1)
                & (lst_error <= 1)
            )

            temp_celsius = (
                raw_temp.astype(np.float32) * 0.02
                - 273.15
            )

            sum_array[good_quality] += (
                temp_celsius[good_quality]
            )

            count_array[good_quality] += 1

        if i % 10 == 0 or i == len(yearly_files):
            print(
                f"Processed {i} of {len(yearly_files)} composites"
            )


    annual_mean = np.full(
        sum_array.shape,
        -9999,
        dtype=np.float32
    )

    valid_pixels = count_array > 0

    annual_mean[valid_pixels] = (
        sum_array[valid_pixels]
        / count_array[valid_pixels]
    ).astype(np.float32)


    lst_path = (
        output_folder
        / f"LST_Annual_Mean_Celsius_{year}.tif"
    )

    count_path = (
        output_folder
        / f"LST_Valid_Composite_Count_{year}.tif"
    )

    output_profile.update(
        dtype="float32",
        count=1,
        nodata=-9999,
        compress="lzw"
    )

    with rasterio.open(lst_path, "w", **output_profile) as dst:
        dst.write(annual_mean, 1)

    count_profile = output_profile.copy()
    count_profile.update(
        dtype="uint16",
        nodata=0
    )

    with rasterio.open(
        count_path, "w", **count_profile
    ) as dst:
        dst.write(count_array, 1)

    west_columns = np.arange(
        annual_mean.shape[1]
    )

    longitudes = (
        output_profile["transform"].c
        + (west_columns + 0.5)
        * output_profile["transform"].a
    )

    western = longitudes < -103
    eastern = longitudes >= -103

    west_valid = valid_pixels[:, western].sum()
    east_valid = valid_pixels[:, eastern].sum()

    print(f"\n{year} results:")
    print(f"Valid annual pixels: {valid_pixels.sum():,}")
    print(f"Western valid pixels: {west_valid:,}")
    print(f"Eastern valid pixels: {east_valid:,}")

    print(
        "Average valid composites per pixel: "
        f"{count_array[valid_pixels].mean():.2f}"
    )

    print(
        "Annual LST range: "
        f"{annual_mean[valid_pixels].min():.2f} to "
        f"{annual_mean[valid_pixels].max():.2f} °C"
    )

    print(f"Saved: {lst_path}")
    print(f"Saved: {count_path}")

print("\n" + "=" * 55)
print("ALL YEARS PROCESSED SUCCESSFULLY!")
print(f"Corrected annual rasters saved in: {output_folder}")
print("=" * 55)
