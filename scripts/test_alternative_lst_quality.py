
from pathlib import Path
import numpy as np
import rasterio

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TEST_FOLDER = (
    PROJECT_ROOT / "data" / "raw" / "LST" / "test_2020_west"
)

temp_file = list(
    TEST_FOLDER.rglob("*LST_Day_1km_doy2020001000000*.tif")
)[0]

qc_file = list(
    TEST_FOLDER.rglob("*QC_Day_doy2020001000000*.tif")
)[0]

with rasterio.open(temp_file) as src:
    temperature = src.read(1)
    transform = src.transform

with rasterio.open(qc_file) as src:
    quality = src.read(1)

valid_temp = (
    (temperature >= 7500)
    & (temperature <= 65500)
)

mandatory_qa = quality & 0b11
data_quality = (quality >> 2) & 0b11
emissivity_error = (quality >> 4) & 0b11
lst_error = (quality >> 6) & 0b11

original_filter = (
    valid_temp
    & (mandatory_qa == 0)
)

inclusive_filter = (
    valid_temp
    & (mandatory_qa <= 1)
)

conservative_filter = (
    valid_temp
    & (mandatory_qa <= 1)
    & (data_quality == 0)
    & (emissivity_error <= 1)
    & (lst_error <= 1)
)

columns = np.arange(temperature.shape[1])
longitudes = transform.c + (columns + 0.5) * transform.a

west = np.broadcast_to(
    longitudes < -103,
    temperature.shape
)

east = ~west

filters = {
    "Original strict filter": original_filter,
    "Inclusive mandatory QA filter": inclusive_filter,
    "Conservative alternative filter": conservative_filter
}

for name, result in filters.items():
    print("\n" + "=" * 60)
    print(name)
    print("=" * 60)

    for region_name, region in [
        ("Western Texas", west),
        ("Eastern Texas", east)
    ]:
        total = int((valid_temp & region).sum())
        accepted = int((result & region).sum())

        percent = (
            100 * accepted / total
            if total > 0 else 0
        )

        print(
            f"{region_name}: {accepted:,} / {total:,} "
            f"({percent:.2f}%)"
        )

print("\nComparison complete.")
