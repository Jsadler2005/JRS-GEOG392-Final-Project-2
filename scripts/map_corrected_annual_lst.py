
from pathlib import Path
import numpy as np
import rasterio
import matplotlib.pyplot as plt


input_folder = Path("data/processed/LST_annual_corrected")
output_folder = Path("outputs/maps/corrected_LST")

output_folder.mkdir(parents=True, exist_ok=True)

years = [2000, 2010, 2020, 2023]


rasters = {}
all_values = []

for year in years:

    raster_path = (
        input_folder /
        f"LST_Annual_Mean_Celsius_{year}.tif"
    )

    if not raster_path.exists():
        raise FileNotFoundError(raster_path)

    with rasterio.open(raster_path) as src:

        data = src.read(1).astype(np.float32)
        nodata = src.nodata
        bounds = src.bounds

        if nodata is not None:
            data[data == nodata] = np.nan

        data[~np.isfinite(data)] = np.nan

        rasters[year] = data
        all_values.append(data[np.isfinite(data)])

        print(
            f"{year}: loaded {np.isfinite(data).sum():,} "
            "valid pixels"
        )


combined_values = np.concatenate(all_values)

vmin = np.percentile(combined_values, 2)
vmax = np.percentile(combined_values, 98)

print(f"\nShared color limits: {vmin:.2f} to {vmax:.2f} °C")

extent = [
    bounds.left,
    bounds.right,
    bounds.bottom,
    bounds.top
]

for year in years:

    plt.figure(figsize=(10, 8))

    image = plt.imshow(
        rasters[year],
        extent=extent,
        origin="upper",
        cmap="inferno",
        vmin=vmin,
        vmax=vmax
    )

    plt.colorbar(
        image,
        label="Land Surface Temperature (°C)"
    )

    plt.title(
        f"Texas Annual Mean Land Surface Temperature - {year}"
    )

    plt.xlabel("Longitude")
    plt.ylabel("Latitude")

    plt.tight_layout()

    output_path = (
        output_folder /
        f"Corrected_LST_Texas_{year}.png"
    )

    plt.savefig(output_path, dpi=300)
    plt.close()

    print(f"Saved: {output_path}")

print("\nAll corrected annual LST maps created!")
