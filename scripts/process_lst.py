
from pathlib import Path
import re

import numpy as np
import rasterio


PROJECT_FOLDER = Path(__file__).resolve().parent.parent

TEMP_FOLDER = PROJECT_FOLDER / "data" / "raw" / "LST" / "temperature"
QC_FOLDER = PROJECT_FOLDER / "data" / "raw" / "LST" / "quality"

OUTPUT_FOLDER = PROJECT_FOLDER / "data" / "processed" / "LST"
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

NODATA_VALUE = -9999.0


def get_date_code(file_path):
    """Extract the year and day-of-year code from a MODIS filename."""
    match = re.search(r"doy(\d{7})", file_path.name)
    return match.group(1) if match else None


def process_lst_file(temp_path, qc_path, output_path):
    """Convert raw MODIS LST to Celsius and retain high-quality pixels."""

    with rasterio.open(temp_path) as temp_src, rasterio.open(qc_path) as qc_src:
        if (
            temp_src.width != qc_src.width
            or temp_src.height != qc_src.height
            or temp_src.transform != qc_src.transform
            or temp_src.crs != qc_src.crs
        ):
            raise ValueError(
                f"Temperature and QC rasters do not align for {temp_path.name}"
            )

        raw_temp = temp_src.read(1)
        qc = qc_src.read(1)

        good_quality = (qc & 0b11) == 0

        valid_temp = (raw_temp >= 7500) & (raw_temp <= 65500)

        temperature_c = raw_temp.astype(np.float32) * 0.02 - 273.15

        temperature_c[~(good_quality & valid_temp)] = NODATA_VALUE

        profile = temp_src.profile.copy()
        profile.update(
            dtype="float32",
            count=1,
            nodata=NODATA_VALUE,
            compress="lzw"
        )

        with rasterio.open(output_path, "w", **profile) as output:
            output.write(temperature_c.astype(np.float32), 1)


def main():
    """Process all LST rasters that have matching QC rasters."""

    temp_files = list(TEMP_FOLDER.glob("*.tif"))
    qc_files = list(QC_FOLDER.glob("*.tif"))

    qc_by_date = {
        get_date_code(path): path
        for path in qc_files
        if get_date_code(path) is not None
    }

    processed = 0
    missing_qc = 0
    errors = 0

    for temp_path in sorted(temp_files):
        date_code = get_date_code(temp_path)

        if date_code is None:
            continue

        qc_path = qc_by_date.get(date_code)

        if qc_path is None:
            print(f"Skipping {date_code}: no matching QC file.")
            missing_qc += 1
            continue

        output_path = OUTPUT_FOLDER / f"LST_Celsius_doy{date_code}.tif"

        try:
            process_lst_file(temp_path, qc_path, output_path)
            processed += 1
        except Exception as error:
            errors += 1
            print(f"ERROR processing {date_code}: {error}")

        if processed % 100 == 0 and processed > 0:
            print(f"Processed {processed} rasters...")

    print("\n--- LST PROCESSING SUMMARY ---")
    print(f"Temperature files found: {len(temp_files)}")
    print(f"Successfully processed: {processed}")
    print(f"Skipped because QC was missing: {missing_qc}")
    print(f"Processing errors: {errors}")
    print(f"Output folder: {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
