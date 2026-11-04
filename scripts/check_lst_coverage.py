
from pathlib import Path
import numpy as np
import rasterio

PROJECT_ROOT = Path(__file__).resolve().parent.parent

FOLDERS_TO_CHECK = {
    "Raw LST temperature": PROJECT_ROOT / "data" / "raw" / "LST" / "temperature",
    "Processed LST": PROJECT_ROOT / "data" / "processed" / "LST",
    "Annual LST": PROJECT_ROOT / "data" / "processed" / "LST_annual",
}

def inspect_raster(path):
    print(f"\nFile: {path.name}")

    with rasterio.open(path) as src:
        print(f"  CRS: {src.crs}")
        print(f"  Dimensions: {src.width} x {src.height}")
        print(f"  Full raster bounds: {src.bounds}")
        print(f"  NoData value: {src.nodata}")

        data = src.read(1, masked=True)
        valid = (~np.ma.getmaskarray(data)) & np.isfinite(data.data)

        if not valid.any():
            print("  No valid pixels found.")
            return

        rows, cols = np.where(valid)

        left, bottom, right, top = rasterio.transform.array_bounds(
            src.height, src.width, src.transform
        )

        west, north = src.transform * (int(cols.min()), int(rows.min()))
        east, south = src.transform * (
            int(cols.max()) + 1, int(rows.max()) + 1
        )

        print(f"  Valid data pixel count: {int(valid.sum()):,}")
        print(f"  Approximate valid data extent:")
        print(f"    West: {min(west, east):.4f}")
        print(f"    East: {max(west, east):.4f}")
        print(f"    South: {min(north, south):.4f}")
        print(f"    North: {max(north, south):.4f}")


def main():
    for label, folder in FOLDERS_TO_CHECK.items():
        print("\n" + "=" * 65)
        print(label)
        print("=" * 65)

        if not folder.exists():
            print(f"Folder not found: {folder}")
            continue

        files = sorted(folder.rglob("*.tif"))

        print(f"GeoTIFF files found: {len(files)}")

        if not files:
            continue

        if label == "Raw LST temperature":
            print("\nFirst five filenames:")
            for path in files[:5]:
                print(f"  {path.name}")

        inspect_raster(files[0])


if __name__ == "__main__":
    main()
