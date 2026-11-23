
from pathlib import Path
import geopandas as gpd

project_folder = Path(__file__).resolve().parent.parent

boundary_file = (
    project_folder
    / "data"
    / "raw"
    / "boundaries"
    / "states"
    / "tl_2025_us_state.shp"
)

if not boundary_file.exists():
    raise FileNotFoundError(
        f"Could not find the boundary file: {boundary_file}\n"
        "Check the folder location and the shapefile name."
    )

states = gpd.read_file(boundary_file)

texas = states[states["STATEFP"] == "48"].copy()

if texas.empty:
    raise ValueError("Texas was not found in the state boundary file.")

output_file = (
    project_folder
    / "data"
    / "raw"
    / "boundaries"
    / "texas_boundary.geojson"
)

texas.to_crs("EPSG:4326").to_file(
    output_file,
    driver="GeoJSON"
)

print("Texas boundary created successfully!")
print(f"Saved to: {output_file}")
print(f"Number of features: {len(texas)}")
