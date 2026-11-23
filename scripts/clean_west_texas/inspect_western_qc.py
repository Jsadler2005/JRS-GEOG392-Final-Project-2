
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

with rasterio.open(temp_file) as temp_src:
    temperature = temp_src.read(1)
    temp_transform = temp_src.transform
    temp_crs = temp_src.crs
    temp_bounds = temp_src.bounds

with rasterio.open(qc_file) as qc_src:
    quality = qc_src.read(1)
    qc_transform = qc_src.transform
    qc_crs = qc_src.crs
    qc_bounds = qc_src.bounds
    qc_nodata = qc_src.nodata

print("--- RASTER ALIGNMENT ---")
print("Temperature CRS:", temp_crs)
print("Quality CRS:", qc_crs)
print("Temperature bounds:", temp_bounds)
print("Quality bounds:", qc_bounds)
print("Same dimensions:", temperature.shape == quality.shape)
print("Same transform:", temp_transform == qc_transform)
print("QC NoData:", qc_nodata)

valid_temp = (temperature >= 7500) & (temperature <= 65500)

columns = np.arange(temperature.shape[1])
longitudes = (
    temp_transform.c
    + (columns + 0.5) * temp_transform.a
)

west = np.broadcast_to(
    longitudes < -103,
    temperature.shape
)

east = ~west

mandatory_qa = quality & 0b11

for name, region in [
    ("WESTERN TEXAS", west),
    ("EASTERN TEXAS", east)
]:
    print(f"\n--- {name} ---")

    selected = valid_temp & region
    selected_qc = quality[selected]
    selected_qa = mandatory_qa[selected]

    print("Valid temperature observations:", int(selected.sum()))

    print("\nMandatory QA category counts:")

    for code in [0, 1, 2, 3]:
        count = int(np.sum(selected_qa == code))
        percent = (
            100 * count / len(selected_qa)
            if len(selected_qa) else 0
        )
        descriptions = {
            0: "Good quality",
            1: "Other quality",
            2: "TBD",
            3: "LST not produced"
        }
        print(
            f"  {code:02b} - {descriptions[code]}: "
            f"{count:,} ({percent:.2f}%)"
        )

    print("\nMost common complete QC values:")

    values, counts = np.unique(
        selected_qc,
        return_counts=True
    )

    order = np.argsort(counts)[::-1]

    for index in order[:10]:
        print(
            f"  QC value {int(values[index])}: "
            f"{int(counts[index]):,} pixels"
        )

print("\nDiagnostic complete.")
