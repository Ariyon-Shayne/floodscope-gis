# Flood Prediction and GIS

This project estimates location-level flood susceptibility from historical observations and terrain. The exported dataset covers Global Flood Database event 4665 in northeast India, dated 2–10 August 2018. The Kerala catalog query returned no matching event in the original study window. The export uses the event footprint and contains 1,500 observations per class.

## Dataset acquisition

1. Paste [the export script](earth_engine/export_flood_samples.js) into the [Earth Engine Code Editor](https://code.earthengine.google.com/). Use an Earth Engine-enabled Google Cloud project.
2. The script is configured for DFO event 4665. Run it and inspect the event footprint, inundation layer, and class counts. Confirm both classes are present before starting the export under **Tasks**.
3. Download the completed Drive export to `data/raw/flood_samples.csv`. Record the DFO ID, date, sampling bounds, class counts, and coverage in the EDA notebook. The script uses a 250 m sampling scale, a fixed seed, and a target of up to 1,500 pixels per class. Label 0 means no flood was detected during the selected event in a qualifying observed pixel.
4. `data/boundaries.geojson` contains the simplified India ADM2 polygons from [geoBoundaries](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/), boundary ID IND-ADM2-76128533, representing 2021 and licensed under ODbL 1.0. The downloaded snapshot contains 735 features. To reproduce it, use the `simplifiedGeometryGeoJSON` URL in the metadata.

Flood observations come from the [Global Flood Database](https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1). Elevation and derived slope use the [SRTM DEM](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003).

Run `python check_samples.py` to check the export schema, observation counts,
invalid or duplicate rows, and class coverage across 0.1-degree spatial
blocks. Confirm both classes in the actual holdout during model development.

## Run the dashboard

From the project root, create a virtual environment with `python -m venv .venv`.
On Windows, run `.venv\Scripts\python.exe -m pip install -r requirements.txt` and use that
interpreter for the commands below.
To rerun the EDA notebook, install JupyterLab in the environment with
`python -m pip install jupyterlab`, launch `python -m jupyterlab`, and run all cells
in `notebooks/flood_eda.ipynb`. The notebook produces the cleaned dataset and saved split. Run `python train.py`
to regenerate the model files, holdout scores, and evaluation. Run `python gis.py`
to save the district join as `data/processed/predictions_by_district.csv`.
Launch the dashboard with `python -m streamlit run app.py`.

## Pipeline

Historical observations and terrain → preprocessing and EDA → spatial holdout → Logistic Regression and Random Forest → evaluation and susceptibility scores → district spatial join → Streamlit and Folium.

The dashboard shows 741 predictions from the eastern holdout starting at 92.8°E. The training set ends west of 92.7°E, with 43 buffer observations excluded. Logistic Regression was selected by training-only spatial cross-validation and scored 0.632 F1 on the holdout. Random Forest scored 0.283 F1 on the same locations. The district join matched 680 points and marked 61 as unmatched.

## Limitations

- The geographic holdout measures transfer within one historical flood event.
- Class-stratified sampling changes the observed class balance. The scores represent relative susceptibility, and the display thresholds are illustrative.
- District associations use simplified 2021 polygons. An unmatched point has no district assigned by the join.

## AI assistance and validation

OpenAI Codex helped interpret the assignment, write the data extraction and modeling code, and build and troubleshoot the dashboard. The project owner registered and selected the noncommercial Earth Engine project. Validation used the real Earth Engine export, an executed EDA notebook, checks for both classes and disjoint spatial blocks, training-only model selection, and browser tests in Chrome. The browser tests exercised risk filtering, a Dibrugarh point popup, and both model evaluation tables.

## Loom walkthrough

- **0:00–0:50** Explain the project goal, study event, and data sources.
- **0:50–1:50** Show the EDA notebook, terrain findings, and geographic holdout with its buffer.
- **1:50–3:05** Explain both classifiers, training-only model selection, and the holdout recall and precision trade-off.
- **3:05–4:40** Open the dashboard, filter to High risk, click a point, and show the comparison tab and district match count.
- **4:40–6:00** Explain limitations, AI assistance, and what you verified. Show the run instructions and repository.
