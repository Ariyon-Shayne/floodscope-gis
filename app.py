"""Interactive flood susceptibility dashboard."""

import html
import json

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from gis import DATA, load_spatial_data

COLORS = {"Low": "#15803d", "Moderate": "#c66a0a", "High": "#b91c1c"}


@st.cache_data
def load_data():
    points, districts = load_spatial_data()
    evaluation = json.loads((DATA / "processed/evaluation.json").read_text(encoding="utf-8"))
    return points, districts, evaluation


st.set_page_config(page_title="Flood susceptibility explorer", page_icon="🌊", layout="wide")
st.title("Flood susceptibility explorer")
st.caption("Northeast India · 2–10 August 2018 · Geographic holdout")

points, districts, evaluation = load_data()
map_tab, model_tab, data_tab = st.tabs(["Risk map", "Model comparison", "Explore the data"])

with map_tab:
    totals = points.risk.value_counts().reindex(COLORS, fill_value=0)
    dots = {"Low": "🟢", "Moderate": "🟠", "High": "🔴"}
    controls, summary = st.columns([3, 2], vertical_alignment="center")
    risks = controls.pills(
        "Risk levels", list(COLORS), default=list(COLORS), selection_mode="multi",
        format_func=lambda risk: f"{dots[risk]} {risk} · {totals[risk]:,}",
    )
    visible = points.loc[points.risk.isin(risks)]
    matched = visible.district.notna().sum()
    summary.markdown(f"**Showing {len(visible):,} of {len(points):,} locations**")
    summary.caption(f"{matched:,} shown locations matched to districts")
    st.caption("Select a point to see its score, district, elevation, and slope.")
    if visible.empty:
        st.info("Select a risk level to show prediction points.")

    west, south, east, north = points.total_bounds
    fmap = folium.Map(tiles="OpenStreetMap")
    fmap.fit_bounds([[south, west], [north, east]])
    folium.GeoJson(
        districts.to_json(drop_id=True), name="District boundaries",
        style_function=lambda _: {"color": "#475569", "weight": 1, "fillOpacity": .07},
        tooltip=folium.GeoJsonTooltip(fields=["district"], aliases=["District"]),
    ).add_to(fmap)
    for row in visible.itertuples():
        district = html.escape(str(row.district)) if pd.notna(row.district) else "Unmatched"
        if row.district_matches > 1:
            district += " (multiple boundary matches)"
        popup = (f"<b>{row.risk} susceptibility</b><br>Score: {row.score:.3f}"
                 f"<br>District: {district}<br>Elevation: {row.elevation_m:.0f} m"
                 f"<br>Slope: {row.slope_deg:.2f}°"
                 f"<br>Location: {row.latitude:.5f}°N, {row.longitude:.5f}°E")
        folium.CircleMarker(
            [row.latitude, row.longitude], radius=5, color=COLORS[row.risk],
            weight=1, fill=True, fill_opacity=.85, tooltip=f"{row.risk} · {row.score:.2f}",
            popup=folium.Popup(popup, max_width=300),
        ).add_to(fmap)
    folium.LayerControl().add_to(fmap)
    st_folium(fmap, use_container_width=True, height=530, returned_objects=[], key="risk-map")

with model_tab:
    names = {"logistic_regression": "Logistic Regression", "random_forest": "Random Forest"}
    selected = names[evaluation["selected_model"]]
    st.subheader(f"{selected} supplies the map scores")
    st.caption(f"Evaluated on {evaluation['holdout_rows']:,} locations. Model selection used five training-only spatial folds.")
    metrics = pd.DataFrame(evaluation["models"]).T.rename(index=names)
    metric_labels = {"accuracy": "Accuracy", "precision": "Flood precision",
                     "recall": "Flood recall", "f1": "Flood F1"}
    display_metrics = metrics[list(metric_labels)].astype(float).rename(columns=metric_labels)
    st.dataframe(
        display_metrics.rename_axis("Model"),
        column_config={label: st.column_config.NumberColumn(format="%.3f")
                       for label in metric_labels.values()},
    )
    st.subheader("Confusion matrices")
    for col, (name, values) in zip(st.columns(2), evaluation["models"].items()):
        col.markdown(f"**{names[name]}**")
        matrix = pd.DataFrame(values["confusion_matrix"],
                              index=["Observed dry", "Observed flooded"],
                              columns=["Predicted dry", "Predicted flooded"])
        col.dataframe(matrix)

with data_tab:
    st.subheader("Terrain at scored locations")
    st.scatter_chart(points, x="elevation_m", y="slope_deg", color="risk",
                     x_label="Elevation (m)", y_label="Slope (degrees)")
    st.subheader("Prediction details")
    st.caption(f"{len(visible):,} locations selected on the Risk map")
    fields = {"district": "District", "risk": "Risk", "score": "Score",
              "elevation_m": "Elevation (m)", "slope_deg": "Slope (degrees)",
              "latitude": "Latitude", "longitude": "Longitude"}
    detail = visible[list(fields)].rename(columns=fields)
    st.dataframe(detail.fillna({"District": "Unmatched"}), hide_index=True,
                 column_config={"Score": st.column_config.NumberColumn(format="%.3f")})
    with st.expander("How to interpret these scores"):
        st.write(
            "The geographic holdout covers one historical flood event. Scores rank "
            "susceptibility within the sampled data. The map uses cutoffs of 0.33 "
            "and 0.66. District matches use simplified 2021 boundaries."
        )
