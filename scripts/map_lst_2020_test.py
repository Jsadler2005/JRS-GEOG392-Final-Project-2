from pathlib import Path
import numpy as np
import rasterio
import matplotlib.pyplot as plt

annual_file = Path(
    "data/processed/LST_2020_test/"
    "LST_Annual_Mean_Celsius_2020.tif"
)

count_file = Path(
    "data/processed/LST_2020_test/"
    "LST_Valid_Composite_Count_2020.tif"
)

output_folder = Path("outputs/maps")
output_folder.mkdir(parents=True, exist_ok=True)

with rasterio.open(annual_file) as src:
    lst = src.read(1).astype(float)
    bounds = src.bounds
    lst[lst == src.nodata] = np.nan

with rasterio.open(count_file) as src:
    counts = src.read(1).astype(float)
    counts[counts == src.nodata] = np.nan

extent = [
    bounds.left,
    bounds.right,
    bounds.bottom,
    bounds.top
]


plt.figure(figsize=(10, 8))

plt.imshow(
    lst,
    extent=extent,
    origin="upper",
    cmap="inferno",
    vmin=15,
    vmax=45
)

plt.colorbar(label="Land Surface Temperature (°C)")
plt.title("Texas Annual Mean Land Surface Temperature - 2020")
plt.xlabel("Longitude")
plt.ylabel("Latitude")
plt.tight_layout()

plt.savefig(
    output_folder / "LST_2020_West_Texas_Test.png",
    dpi=300
)

plt.close()


plt.figure(figsize=(10, 8))

plt.imshow(
    counts,
    extent=extent,
    origin="upper",
    cmap="viridis",
    vmin=0,
    vmax=47
)

plt.colorbar(label="Number of Valid 8-Day Observations")
plt.title("Texas MODIS LST Data Coverage - 2020")
plt.xlabel("Longitude")
plt.ylabel("Latitude")
plt.tight_layout()

plt.savefig(
    output_folder / "LST_2020_Observation_Count_Test.png",
    dpi=300
)

plt.close()

print("Both test maps were created successfully!")
print("Check the outputs/maps folder.")