\## PM2.5 Population-Weighted Exposure Analysis (2000–2023)



\### Data Sources



To keep the repository lightweight, large raw datasets are not included in GitHub. Please download the required datasets from the official sources listed below.



\#### 1. Annual PM2.5 Concentrations



\- \*\*Source:\*\* Atmospheric Composition Analysis Group (ACAG)

\- \*\*Product:\*\* SatPM V5.NA.05

\- \*\*Spatial coverage:\*\* North America

\- \*\*Temporal coverage:\*\* 2000–2023

\- \*\*Temporal resolution:\*\* Annual

\- \*\*File format:\*\* ASCII grid (.asc.zip)

\- \*\*Download:\*\* https://www.satpm.org/v5-na-05

\- \*\*Storage directory:\*\* `data/ACAG\\\_PM2.5 raw product/`



Download the annual total PM2.5 concentration files for all years from 2000 to 2023.



Example filename:



`V5NA05.HybridPM25.xNorthAmerica.2023001-2023364.asc.zip`



\#### 2. Population Distribution



\- \*\*Source:\*\* European Commission, Joint Research Centre (JRC)

\- \*\*Product:\*\* GHS-POP R2023A

\- \*\*Spatial resolution:\*\* 1 km

\- \*\*Coordinate system:\*\* World Mollweide (54009)

\- \*\*Required years:\*\* 2000, 2005, 2010, 2015, 2020, and 2025

\- \*\*Download:\*\* https://human-settlement.emergency.copernicus.eu/ghs\_pop2023.php

\- \*\*Storage directory:\*\* `data/popluation/`



Download the global population grids at 1 km resolution in the World Mollweide projection.



Required files:



\- `GHS\\\_POP\\\_E2000\\\_GLOBE\\\_R2023A\\\_54009\\\_1000\\\_V1\\\_0.zip`

\- `GHS\\\_POP\\\_E2005\\\_GLOBE\\\_R2023A\\\_54009\\\_1000\\\_V1\\\_0.zip`

\- `GHS\\\_POP\\\_E2010\\\_GLOBE\\\_R2023A\\\_54009\\\_1000\\\_V1\\\_0.zip`

\- `GHS\\\_POP\\\_E2015\\\_GLOBE\\\_R2023A\\\_54009\\\_1000\\\_V1\\\_0.zip`

\- `GHS\\\_POP\\\_E2020\\\_GLOBE\\\_R2023A\\\_54009\\\_1000\\\_V1\\\_0.zip`

\- `GHS\\\_POP\\\_E2025\\\_GLOBE\\\_R2023A\\\_54009\\\_1000\\\_V1\\\_0.zip`



\#### 3. County Boundaries



\- \*\*Source:\*\* U.S. Census Bureau

\- \*\*Product:\*\* 2025 TIGER/Line County Shapefile

\- \*\*Download:\*\* https://www2.census.gov/geo/tiger/TIGER2025/COUNTY/

\- \*\*Required file:\*\* `tl\\\_2025\\\_us\\\_county.zip`

\- \*\*Storage directory:\*\* `data/boundaries/`



\### Analysis Notebooks



| Notebook | Description |

|---|---|

| `scripts/PM2.5\\\_Texas.ipynb` | Preparation and processing of annual PM2.5 data for Texas |

| `scripts/PopulationExposure\\\_trend.ipynb` | Comparison of population-weighted and unweighted PM2.5 exposure trends |

| `scripts/Texas\\\_County\\\_PM25\\\_Weighted\\\_Exposure.ipynb` | Calculation and visualization of county-level population-weighted PM2.5 exposure |



### Analysis Outputs

The generated analysis results are included in the repository.

- **County-level exposure maps:** `outputs/maps/County_Population_Weighted_PM25/`
- **County-level exposure table:** `outputs/tables/Texas_County_PM25_Exposure_2000_2023.csv`
- **Statewide annual PM2.5 exposure table:** [View CSV](outputs/tables/PM25_Texas_Annual_Summary_2000_2023.csv)
- **Population-weighted vs. unweighted exposure:** `outputs/figures/FigureA_Weighted_vs_Unweighted.png`
- **Population weighting gap:** `outputs/figures/FigureB_Population_Weighting_Gap.png`

The county-level exposure dataset contains 6,096 county-year records covering 254 Texas counties from 2000 to 2023.

### PM2.5 Spatiotemporal Analysis

The outputs are available in
[`outputs/PM2.5_spatiotemporal_analysis/`](outputs/PM2.5_spatiotemporal_analysis/).

- Annual PM2.5 summary statistics (2000–2023)
- Annual mean PM2.5 concentrations and linear trends
- Annual spatial distributions of PM2.5
- Long-term mean and interannual variability maps
- PM2.5 concentration changes between 2000 and 2023
- Pixel-level linear trend maps

### Analysis Scripts

| Python Script | Description |
|---|---|
| `scripts/PM2.5_Texas.py` | Preparation and processing of annual PM2.5 data for Texas |
| `scripts/PopulationExposure_trend.py` | Comparison of population-weighted and unweighted PM2.5 exposure trends |
| `scripts/Texas_County_PM25_Weighted_Exposure.py` | Calculation and visualization of county-level population-weighted PM2.5 exposure |
| `scripts/PM25_Spatiotemporal_Analysis.py` | Analysis and visualization of annual PM2.5 concentrations, spatial variability, and long-term trends across Texas from 2000 to 2023 |


\### Reproducibility



Download the raw datasets from the official sources and place them in the corresponding directories before running the analysis notebooks.



Raw datasets are excluded from version control using `.gitignore`. Generated tables and figures are provided directly in the repository for convenient access and interpretation.



\- \*\*Statewide annual PM2.5 exposure table:\*\* 

&#x20; `outputs/tables/pm25\_population\_exposure/Texas\_PM25\_Population\_Exposure\_2000\_2023.csv`

