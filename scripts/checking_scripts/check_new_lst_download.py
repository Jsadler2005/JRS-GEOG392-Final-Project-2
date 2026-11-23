
from pathlib import Path
import rasterio
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TEST_FOLDER = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "LST"
    / "test_2020_west"
)

files = list(TEST_FOLDER.rglob("*.tif"))

print(f"GeoTIFF files found: {len(files)}")

for file in files:
    print("\n" + "=" * 60)
    print(file.name)

    with rasterio.open(file) as src:
        print(f"Layer dimensions: {src.width} x {src.height}")
        print(f"CRS: {src.crs}")
        print(f"Bounds: {src.bounds}")
        print(f"NoData: {src.nodata}")

        data = src.read(1, masked=True)

        valid = (
            (~np.ma.getmaskarray(data))
            & np.isfinite(data.data)
        )

        print(f"Valid pixels: {int(valid.sum()):,}")

        if valid.any():
            rows, cols = np.where(valid)

            west, north = src.transform * (
                int(cols.min()), int(rows.min())
            )

            east, south = src.transform * (
                int(cols.max()) + 1, int(rows.max()) + 1
            )

            print(
                "Valid-data extent: "
                f"West={min(west, east):.4f}, "
                f"East={max(west, east):.4f}, "
                f"South={min(north, south):.4f}, "
                f"North={max(north, south):.4f}"
            )
