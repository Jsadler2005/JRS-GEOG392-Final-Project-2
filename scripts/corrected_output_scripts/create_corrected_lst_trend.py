
from pathlib import Path
import numpy as np
import rasterio
import matplotlib.pyplot as plt


input_folder = Path("data/processed/LST_annual_corrected")

raster_output_folder = Path("outputs/trend_rasters")
map_output_folder = Path("outputs/maps/corrected_LST")

raster_output_folder.mkdir(parents=True, exist_ok=True)
map_output_folder.mkdir(parents=True, exist_ok=True)

years = np.arange(2000, 2024)
minimum_observations = 18

trend_raster = (
    raster_output_folder /
    "LST_Trend_2000_2023_Corrected.tif"
)

trend_map = (
    map_output_folder /
    "Corrected_LST_Trend_2000_2023.png"
)


data_stack = []
reference_profile = None

for year in years:

    raster_path = (
        input_folder /
        f"LST_Annual_Mean_Celsius_{year}.tif"
    )

    if not raster_path.exists():
        raise FileNotFoundError(raster_path)

    with rasterio.open(raster_path) as src:

        data = src.read(1).astype(np.float32)

        if reference_profile is None:
            reference_profile = src.profile.copy()
            reference_shape = src.shape
            reference_transform = src.transform
            reference_crs = src.crs
            bounds = src.bounds

        else:
            if (
                src.shape != reference_shape
                or src.transform != reference_transform
                or src.crs != reference_crs
            ):
                raise RuntimeError(
                    f"Raster grid does not match: {year}"
                )

        if src.nodata is not None:
            data[data == src.nodata] = np.nan

        data[~np.isfinite(data)] = np.nan

        data_stack.append(data)

    print(f"Loaded LST for {year}")


data_stack = np.stack(data_stack, axis=0)

print("\nAll 24 annual rasters loaded.")
print(f"Stack dimensions: {data_stack.shape}")


x = years.astype(np.float64)[:, None, None]

valid = np.isfinite(data_stack)

y = np.where(valid, data_stack, 0).astype(np.float64)
w = valid.astype(np.float64)

n = w.sum(axis=0)
sum_x = (w * x).sum(axis=0)
sum_y = y.sum(axis=0)
sum_xx = (w * x * x).sum(axis=0)
sum_xy = (y * x).sum(axis=0)

denominator = n * sum_xx - sum_x ** 2

slope = np.full(
    n.shape,
    -9999,
    dtype=np.float32
)

eligible = (
    (n >= minimum_observations)
    & (denominator > 0)
)

slope[eligible] = (
    (n[eligible] * sum_xy[eligible]
     - sum_x[eligible] * sum_y[eligible])
    / denominator[eligible]
).astype(np.float32)

print("\nTrend calculation complete.")
print(f"Pixels with enough observations: {eligible.sum():,}")


trend_profile = reference_profile.copy()

trend_profile.update(
    dtype="float32",
    count=1,
    nodata=-9999,
    compress="lzw"
)

with rasterio.open(trend_raster, "w", **trend_profile) as dst:
    dst.write(slope, 1)

print(f"Saved trend raster: {trend_raster}")


valid_slopes = slope[eligible]

limit = np.percentile(np.abs(valid_slopes), 98)

if limit == 0:
    limit = 0.01

plt.figure(figsize=(10, 8))

image = plt.imshow(
    np.where(eligible, slope, np.nan),
    extent=[
        bounds.left,
        bounds.right,
        bounds.bottom,
        bounds.top
    ],
    origin="upper",
    cmap="RdBu_r",
    vmin=-limit,
    vmax=limit
)

plt.colorbar(
    image,
    label="LST Trend (°C per year)"
)

plt.title(
    "Texas Land Surface Temperature Trend, 2000–2023"
)

plt.xlabel("Longitude")
plt.ylabel("Latitude")
plt.tight_layout()

plt.savefig(trend_map, dpi=300)
plt.close()


print("\n" + "=" * 55)
print("CORRECTED LST TREND RESULTS")
print("=" * 55)

print(f"Minimum trend: {valid_slopes.min():.4f} °C/year")
print(f"Maximum trend: {valid_slopes.max():.4f} °C/year")
print(f"Mean trend: {valid_slopes.mean():.4f} °C/year")
print(f"Median trend: {np.median(valid_slopes):.4f} °C/year")

print(f"\nMap saved: {trend_map}")
print("\nCorrected LST trend analysis complete!")
