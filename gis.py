"""Join holdout predictions to the simplified district polygons."""

from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def load_spatial_data():
    predictions = pd.read_csv(DATA / "processed/predictions.csv")
    districts = gpd.read_file(DATA / "boundaries.geojson").to_crs(4326)
    districts = districts[["shapeID", "shapeName", "geometry"]].rename(
        columns={"shapeID": "district_id", "shapeName": "district"})
    points = gpd.GeoDataFrame(
        predictions,
        geometry=gpd.points_from_xy(predictions.longitude, predictions.latitude),
        crs=4326,
    )
    joined = points.sjoin(districts, how="left", predicate="intersects")
    # Keep a single observation on shared edges and expose ambiguous matches.
    joined["district_matches"] = joined.district_id.notna().groupby(level=0).transform("sum")
    joined = joined.sort_values("district_id", kind="stable")
    joined = joined.loc[~joined.index.duplicated()].sort_index().drop(columns="index_right")
    west, south, east, north = points.total_bounds
    nearby = districts.cx[west - .15:east + .15, south - .15:north + .15]
    return joined, nearby


if __name__ == "__main__":
    points, _ = load_spatial_data()
    points.drop(columns="geometry").to_csv(DATA / "processed/predictions_by_district.csv", index=False)
    print(f"Matched {points.district.notna().sum()} of {len(points)} locations.")
    print(f"Multiple district matches: {points.district_matches.gt(1).sum()}")
