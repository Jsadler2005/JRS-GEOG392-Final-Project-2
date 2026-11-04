from pathlib import Path
import numpy as np
import rasterio


input_folder = Path("data/raw/LST/test_2020_west")

output_folder = Path("data/processed/LST_2020_test")
output_folder.mkdir(parents=True, exist_ok=True)

output_lst = output_folder / "LST_Annual_Mean_Celsius_2020.tif"
output_count = output_folder / "LST_Valid_Composite_Count_2020.tif"


temperature_files = sorted(
    input_folder.glob("*LST_Day_1km*.tif")
)

if not temperature_files:
    raise FileNotFoundError(
        f"No temperature GeoTIFFs found in {input_folder}"
    )

print(f"Found {len(temperature_files)} temperature files.")


sum_array = None
count_array = None
output_profile = None

for i, temp_path in enumerate(temperature_files, start=1):

    qc_path = Path(
        str(temp_path).replace("LST_Day_1km", "QC_Day")
    )

    if not qc_path.exists():
        print(f"WARNING: Missing QC file for {temp_path.name}")
        continue

    with rasterio.open(temp_path) as temp_src, \
         rasterio.open(qc_path) as qc_src:

        if temp_src.shape != qc_src.shape:
            print(f"WARNING: Dimensions do not match: {temp_path.name}")
            continue

        if temp_src.transform != qc_src.transform:
            print(f"WARNING: Transforms do not match: {temp_path.name}")
            continue

        raw_temp = temp_src.read(1)
        quality = qc_src.read(1)

        if sum_array is None:
            sum_array = np.zeros(raw_temp.shape, dtype=np.float64)
            count_array = np.zeros(raw_temp.shape, dtype=np.uint16)

            output_profile = temp_src.profile.copy()

        valid_temp = (raw_temp >= 7500) & (raw_temp <= 65500)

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

        temp_celsius = raw_temp.astype(np.float32) * 0.02 - 273.15

        sum_array[good_quality] += temp_celsius[good_quality]
        count_array[good_quality] += 1

    if i % 10 == 0 or i == len(temperature_files):
        print(f"Processed {i} of {len(temperature_files)} files.")


if sum_array is None:
    raise RuntimeError("No files were successfully processed.")

annual_mean = np.full(
    sum_array.shape,
    -9999,
    dtype=np.float32
)

valid_pixels = count_array > 0

annual_mean[valid_pixels] = (
    sum_array[valid_pixels] / count_array[valid_pixels]
).astype(np.float32)


output_profile.update(
    dtype="float32",
    count=1,
    nodata=-9999,
    compress="lzw"
)

with rasterio.open(output_lst, "w", **output_profile) as dst:
    dst.write(annual_mean, 1)


count_profile = output_profile.copy()
count_profile.update(dtype="uint16", nodata=0)

with rasterio.open(output_count, "w", **count_profile) as dst:
    dst.write(count_array, 1)


with rasterio.open(output_lst) as src:
    bounds = src.bounds
    transform = src.transform

    west_limit = -103

    columns = np.arange(src.width)
    longitudes = transform.c + (columns + 0.5) * transform.a

    west_columns = longitudes < west_limit
    east_columns = longitudes >= west_limit

    west_valid = valid_pixels[:, west_columns].sum()
    east_valid = valid_pixels[:, east_columns].sum()

    print("\n" + "=" * 50)
    print("2020 TEST ANNUAL LST RESULTS")
    print("=" * 50)

    print(f"Annual raster: {output_lst}")
    print(f"Valid pixels: {valid_pixels.sum():,}")
    print(f"Western Texas valid pixels: {west_valid:,}")
    print(f"Eastern Texas valid pixels: {east_valid:,}")

    print(f"\nRaster bounds: {bounds}")
    print(f"Temperature range: "
          f"{annual_mean[valid_pixels].min():.2f} to "
          f"{annual_mean[valid_pixels].max():.2f} °C")

    print(f"Average valid composites per pixel: "
          f"{count_array[valid_pixels].mean():.2f}")

    print(f"Maximum valid composites per pixel: "
          f"{count_array.max()}")

print("\n2020 test processing complete!")