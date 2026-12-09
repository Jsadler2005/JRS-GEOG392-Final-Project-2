#!/usr/bin/env python
# coding: utf-8

# In[1]:


import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Find the repository root automatically
def find_repo_root(start: Path) -> Path:
    start = start.resolve()
    for directory in (start, *start.parents):
        if (directory / "scripts").is_dir() and (directory / "outputs").is_dir():
            return directory
    raise FileNotFoundError("Cannot locate the project root directory.")

REPO_ROOT = Path(__file__).resolve().parents[1]
csv_file = (REPO_ROOT.parent / "data" / "processed" 
            / "Texas_PM25_Population_Exposure_2000_2023.csv")
# Output directory for presentation figures
output_dir = REPO_ROOT / "outputs" / "figures"

output_dir.mkdir(parents=True, exist_ok=True)
print("Repository root:", REPO_ROOT)
print("Input CSV:", csv_file)
print("Output directory:", output_dir)
if not csv_file.is_file():
    raise FileNotFoundError(f"Input CSV not found: {csv_file}")

# In[2]:


# Load data
df = pd.read_csv(csv_file)
df = df.sort_values("Year").copy()
required = ["Year", "PM25_Unweighted", "PM25_Population_Weighted"]
if not set(required).issubset(df.columns):
    raise ValueError(f"Missing columns: {set(required)-set(df.columns)}")
df["Gap"] = df["PM25_Population_Weighted"] - df["PM25_Unweighted"]
print(df[["Year", "PM25_Unweighted", "PM25_Population_Weighted", "Gap"]].head())

# In[3]:


# Figure A: Weighted vs Unweighted
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.plot(df["Year"], df["PM25_Unweighted"], color="#2879B9", linewidth=2.3,
        marker="o", markersize=4, label="Unweighted mean")
ax.plot(df["Year"], df["PM25_Population_Weighted"], color="#D17B32", linewidth=2.3,
        marker="s", markersize=4, label="Population-weighted mean")
ax.set_title("Population-Weighted vs. Unweighted PM2.5", fontsize=14, fontweight="bold")
ax.set_xlabel("Year")
ax.set_ylabel("PM2.5 (µg/m³)")
ax.set_xticks(np.arange(2000, 2024, 4))
ax.grid(alpha=0.2)
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(output_dir / "FigureA_Weighted_vs_Unweighted.png", dpi=300, bbox_inches="tight")
plt.show()
plt.close(fig)

# In[4]:


# Figure B: Population-weighting gap
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.bar(df["Year"], df["Gap"], color=np.where(df["Gap"] >= 0, "#D17B32", "#2879B9"), width=0.75)
ax.axhline(0, color="black", linewidth=0.9)
ax.set_title("Effect of Population Weighting on PM2.5", fontsize=14, fontweight="bold")
ax.set_xlabel("Year")
ax.set_ylabel("Weighted − Unweighted PM2.5 (µg/m³)")
ax.set_xticks(np.arange(2000, 2024, 4))
ax.grid(axis="y", alpha=0.2)
fig.tight_layout()
fig.savefig(output_dir / "FigureB_Population_Weighting_Gap.png", dpi=300, bbox_inches="tight")
plt.show()
plt.close(fig)

# In[6]:


# Summary statistics
print("\nPopulation weighting summary")
print("--------------------------------")
print("Mean gap:", round(df["Gap"].mean(), 3), "µg/m³")
print("Years weighted > unweighted:", int((df["Gap"] > 0).sum()), "of", len(df))
print("Maximum gap:", round(df["Gap"].max(), 3), "µg/m³")
print("Minimum gap:", round(df["Gap"].min(), 3), "µg/m³")
if "Coverage_Percent" in df.columns:
    print("Minimum population coverage:", round(df["Coverage_Percent"].min(), 2), "%")
print("\nSaved figures to:", output_dir)
