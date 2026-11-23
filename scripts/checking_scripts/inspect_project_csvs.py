
from pathlib import Path
import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parent.parent

csv_files = [
    path
    for path in PROJECT_FOLDER.rglob("*.csv")
    if ".venv" not in path.parts
    and ".git" not in path.parts
]

print(f"Found {len(csv_files)} CSV file(s).")

for path in csv_files:
    print("\n" + "=" * 65)
    print(f"FILE: {path.relative_to(PROJECT_FOLDER)}")
    print("=" * 65)

    try:
        df = pd.read_csv(path, nrows=8)
        print("Columns:", list(df.columns))
        print("\nFirst 8 rows:")
        print(df.to_string(index=False))
    except Exception as error:
        print(f"Could not read this CSV: {error}")
