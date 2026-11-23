
from pathlib import Path

import numpy as np
import rasterio
import matplotlib.pyplot as plt
from rasterio.plot import plotting_extent

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RASTER_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "LST_annual"
    / "LST_Annual_Mean_Celsius_2020.tif"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "outputs"
    / "maps"
    / "LST_Data_Coverage_2020.png"
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with rasterio.open(RASTER_FILE) as src:
    data = src.read(1, masked=True)
    extent = plotting_extent(src)

    valid = (
        (~np.ma.getmaskarray(data))
        & np.isfinite(data.data)
        & (data.data != -9999)
    )

    coverage = np.where(valid, 1, 0)

    print("2020 LST Coverage")
    print("-----------------")
    print(f"Valid pixels: {int(valid.sum()):,}")
    print(f"Missing pixels: {int((~valid).sum()):,}")
    print(f"Percent valid: {100 * valid.mean():.2f}%")
    print(f"Raster bounds: {src.bounds}")

    print("\nCoverage by longitude:")
    columns = np.array_split(np.arange(src.width), 12)

    for i, cols in enumerate(columns):
        section = valid[:, cols]
        percentage = 100 * section.mean()
        print(f"Section {i + 1:02d}: {percentage:.1f}% valid")

fig, ax = plt.subplots(figsize=(12, 8))

ax.imshow(
    coverage,
    extent=extent,
    origin="upper",
    cmap="RdYlGn",
    vmin=0,
    vmax=1,
    interpolation="nearest"
)

ax.set_title("Texas MODIS LST Data Coverage (2020)")
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")

ax.text(
    0.02,
    0.02,
    "Green = valid LST data | Red = missing LST data",
    transform=ax.transAxes,
    fontsize=10,
    bbox={"facecolor": "white", "alpha": 0.8}
)

ax.grid(True, linestyle="--", alpha=0.4)

plt.tight_layout()
plt.savefig(OUTPUT_FILE, dpi=300)
plt.close()

print(f"\nCoverage map saved to: {OUTPUT_FILE}")
