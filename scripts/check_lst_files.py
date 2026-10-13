
from pathlib import Path
import re

# Locate the main project folder.
project_folder = Path(__file__).resolve().parent.parent

# Locate the two folders containing the downloaded GeoTIFF files.
temperature_folder = project_folder / "data" / "raw" / "LST" / "temperature"
quality_folder = project_folder / "data" / "raw" / "LST" / "quality"

# Find all TIFF files in each folder.
temperature_files = list(temperature_folder.glob("*.tif"))
quality_files = list(quality_folder.glob("*.tif"))

# Extract the year and day-of-year from each filename.
def get_date_code(file_path):
    match = re.search(r"doy(\d{7})", file_path.name)
    return match.group(1) if match else None

temperature_dates = {
    get_date_code(file) for file in temperature_files
}
quality_dates = {
    get_date_code(file) for file in quality_files
}

# Remove any filenames that did not contain a recognizable date.
temperature_dates.discard(None)
quality_dates.discard(None)

# Compare the two collections.
missing_quality = temperature_dates - quality_dates
extra_quality = quality_dates - temperature_dates

print("\n--- LST FILE CHECK ---")
print("Temperature files found:", len(temperature_files))
print("Quality files found:", len(quality_files))
print("Unique temperature dates:", len(temperature_dates))
print("Unique quality dates:", len(quality_dates))

if temperature_dates:
    print("First temperature date code:", min(temperature_dates))
    print("Last temperature date code:", max(temperature_dates))

if quality_dates:
    print("First quality date code:", min(quality_dates))
    print("Last quality date code:", max(quality_dates))

print("\nTemperature dates without matching QC files:",
      len(missing_quality))

if missing_quality:
    print("First 10 missing QC date codes:",
          sorted(missing_quality)[:10])

print("\nQC dates without matching temperature files:",
      len(extra_quality))

if extra_quality:
    print("Dates missing temperature files:", sorted(extra_quality))

# Check whether the folders exist.
if not temperature_folder.exists():
    print("\nWARNING: Temperature folder not found:", temperature_folder)

if not quality_folder.exists():
    print("\nWARNING: Quality folder not found:", quality_folder)
