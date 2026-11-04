
from pathlib import Path
import numpy as np
import rasterio

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TEST_FOLDER = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "LST"
    / "test_2020_west"
)

temperature_files = list(
    TEST_FOLDER.rglob("*LST_Day_1km_doy2020001000000*.tif")
)

quality_files = list(
    TEST_FOLDER.rglob("*QC_Day_doy2020001000000*.tif")
)

if not temperature_files:
    raise FileNotFoundError("2020 temperature file not found.")

if not quality_files:
    raise FileNotFoundError("2020 quality-control file not found.")

temperature_file = temperature_files[0]
quality_file = quality_files[0]

print("Temperature file:", temperature_file.name)
print("Quality file:", quality_file.name)

with rasterio.open(temperature_file) as temp_src:
    temperature = temp_src.read(1)
    transform = temp_src.transform

with rasterio.open(quality_file) as qc_src:
    quality = qc_src.read(1)

if temperature.shape != quality.shape:
    raise ValueError("Temperature and quality rasters have different dimensions.")

valid_temperature = (
    (temperature >= 7500)
    & (temperature <= 65500)
)

good_quality = (quality & 0b11) == 0

valid_after_qc = valid_temperature & good_quality

columns = np.arange(temperature.shape[1])
longitudes = transform.c + (columns + 0.5) * transform.a
west_columns = longitudes < -103

western_raw = valid_temperature[:, west_columns]
western_good = valid_after_qc[:, west_columns]

eastern_raw = valid_temperature[:, ~west_columns]
eastern_good = valid_after_qc[:, ~west_columns]

print("\n--- WESTERN TEXAS ---")
print(f"Raw valid pixels: {int(western_raw.sum()):,}")
print(f"Valid after quality control: {int(western_good.sum()):,}")

if western_raw.sum() > 0:
    print(
        "Percent retained after QC: "
        f"{100 * western_good.sum() / western_raw.sum():.2f}%"
    )

print("\n--- EASTERN TEXAS ---")
print(f"Raw valid pixels: {int(eastern_raw.sum()):,}")
print(f"Valid after quality control: {int(eastern_good.sum()):,}")

if eastern_raw.sum() > 0:
    print(
        "Percent retained after QC: "
        f"{100 * eastern_good.sum() / eastern_raw.sum():.2f}%"
    )

print("\n--- OVERALL ---")
print(f"Raw valid pixels: {int(valid_temperature.sum()):,}")
print(f"Valid after QC: {int(valid_after_qc.sum()):,}")

print("\nTest complete.")
