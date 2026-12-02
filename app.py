import os
import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
from datetime import datetime

# Import backend engine & maritime borders
from engine.h3_indexer import H3Indexer
from engine.anomaly_detector import AnomalyDetector, haversine_distance_km
from engine.maritime_borders import (
    MARITIME_COUNTRIES, 
    STRATEGIC_CHOKEPOINTS, 
    get_all_border_paths, 
    get_chokepoint_data
)

st.set_page_config(
    page_title="Maritime AIS Dark Fleet & Sovereign Sea Border Navigator",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Google Maps & Tactical Maritime UI CSS with Ultra-High Visibility
st.markdown("""
<style>
    /* Global App Background & Text */
    .stApp {
        background-color: #0b1329 !important;
        color: #f8fafc !important;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }
    
    /* Ensure ALL Headings and Paragraphs are Crystal Clear */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
        font-weight: 800 !important;
        letter-spacing: -0.01em;
    }
    p, span, div, li {
        color: #f1f5f9;
    }
    
    /* Captions & Subtexts */
    .stCaption, [data-testid="stCaptionContainer"] {
        color: #94a3b8 !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
    }

    /* TABS STYLING - MAXIMUM CONTRAST */
    [data-baseweb="tab-list"] {
        background-color: #1e293b !important;
        border: 1px solid #334155 !important;
        border-radius: 10px !important;
        padding: 6px !important;
        gap: 6px !important;
        margin-bottom: 16px !important;
    }
    [data-baseweb="tab"] {
        color: #f1f5f9 !important; /* Bright white-grey for inactive tabs */
        font-size: 0.95rem !important;
        font-weight: 700 !important;
        background-color: #0f172a !important;
        border: 1px solid #334155 !important;
        border-radius: 8px !important;
        padding: 10px 16px !important;
        transition: all 0.2s ease-in-out !important;
    }
    [data-baseweb="tab"]:hover {
        color: #ffffff !important;
        background-color: #3b82f6 !important;
        border-color: #60a5fa !important;
    }
    [data-baseweb="tab"][aria-selected="true"] {
        color: #ffffff !important;
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
        border: 1px solid #60a5fa !important;
        font-weight: 800 !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.4) !important;
    }
    [data-baseweb="tab"] p, [data-baseweb="tab"] span {
        color: inherit !important;
        font-weight: inherit !important;
        font-size: inherit !important;
    }

    /* STREAMLIT METRICS (st.metric) OVERRIDES */
    [data-testid="stMetric"] {
        background: #1e293b !important;
        border: 1px solid #334155 !important;
        border-radius: 10px !important;
        padding: 16px 20px !important;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.3) !important;
    }
    [data-testid="stMetricLabel"] {
        color: #cbd5e1 !important; /* Bright crisp text */
        font-size: 0.88rem !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    [data-testid="stMetricLabel"] > div, [data-testid="stMetricLabel"] p {
        color: #cbd5e1 !important;
        font-size: 0.88rem !important;
        font-weight: 700 !important;
    }
    [data-testid="stMetricValue"] {
        color: #38bdf8 !important; /* Bright cyan text */
        font-size: 2.1rem !important;
        font-weight: 900 !important;
        text-shadow: 0 0 10px rgba(56, 189, 248, 0.25) !important;
    }
    [data-testid="stMetricValue"] > div {
        color: #38bdf8 !important;
        font-size: 2.1rem !important;
        font-weight: 900 !important;
    }

    /* CUSTOM METRIC CARDS */
    .metric-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 12px;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.3);
    }
    .metric-card-alert {
        background: linear-gradient(135deg, #450a0a 0%, #1f1118 100%);
        border: 1px solid #ef4444;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 12px;
        box-shadow: 0 4px 14px rgba(239, 68, 68, 0.3);
    }
    .metric-label {
        font-size: 0.85rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #cbd5e1 !important; /* Bright legible label */
    }
    .metric-val {
        font-size: 2rem;
        font-weight: 900;
        color: #38bdf8 !important; /* Bright glowing cyan */
        margin-top: 4px;
        text-shadow: 0 0 8px rgba(56, 189, 248, 0.25);
    }
    .metric-val-alert {
        font-size: 2rem;
        font-weight: 900;
        color: #f87171 !important; /* Bright warning red */
        margin-top: 4px;
        text-shadow: 0 0 8px rgba(248, 113, 113, 0.25);
    }

    /* STREAMLIT DATAFRAMES & TABLES - HIGH CONTRAST */
    [data-testid="stDataFrame"], .stDataFrame {
        background: #1e293b !important;
        border: 1px solid #334155 !important;
        border-radius: 10px !important;
        padding: 4px !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
    }
    [data-testid="stDataFrame"] table {
        color: #f8fafc !important;
    }
    [data-testid="stDataFrame"] th {
        background-color: #0f172a !important;
        color: #38bdf8 !important;
        font-weight: 800 !important;
        font-size: 0.9rem !important;
        border-bottom: 2px solid #334155 !important;
    }
    [data-testid="stDataFrame"] td {
        color: #f1f5f9 !important;
        font-size: 0.88rem !important;
    }

    /* Google Maps Style Chips */
    .gmaps-chip {
        display: inline-block;
        padding: 6px 14px;
        border-radius: 18px;
        font-size: 0.85rem;
        font-weight: 700;
        margin-right: 6px;
        margin-bottom: 6px;
        background: #1e293b;
        color: #ffffff;
        border: 1px solid #3b82f6;
        text-decoration: none;
        cursor: pointer;
    }
    .gmaps-chip:hover {
        background: #2563eb;
        border-color: #60a5fa;
        color: #ffffff;
    }

    /* Country Sea Border Info Badge */
    .country-badge {
        background: linear-gradient(135deg, #172554 0%, #1e1b4b 100%);
        border: 1px solid #3b82f6;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 14px;
        box-shadow: 0 4px 14px rgba(59, 130, 246, 0.25);
    }

    /* Sidebar Form Controls */
    [data-testid="stSidebar"] {
        background-color: #0f172a !important;
        border-right: 1px solid #1e293b !important;
    }
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #f8fafc !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
    }
    [data-testid="stSidebar"] .stSelectbox div {
        color: #f8fafc !important;
        font-weight: 600 !important;
    }
    [data-testid="stSidebar"] [data-testid="stCheckbox"] span {
        color: #f8fafc !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data(file_path: str):
    if not os.path.exists(file_path):
        return None
    df = pd.read_csv(file_path)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    return df

@st.cache_data
def run_cached_pipeline(file_path: str, h3_res: int, blackout_threshold: float, max_drift_speed: float, min_rendezvous_dur: float, max_heading_delta: float):
    raw_df = pd.read_csv(file_path)
    raw_df['timestamp'] = pd.to_datetime(raw_df['timestamp'])
    
    indexer = H3Indexer(resolution=h3_res)
    detector = AnomalyDetector(
        max_normal_speed_knots=35.0,
        blackout_threshold_mins=blackout_threshold,
        drift_speed_max_knots=max_drift_speed,
        rendezvous_min_duration_mins=min_rendezvous_dur,
        max_heading_delta_deg=max_heading_delta,
        max_proximity_meters=800.0
    )
    
    h3_col = f'h3_res{h3_res}'
    indexed_df = indexer.add_h3_indices(raw_df.copy(), col_name=h3_col)
    blackouts_df = detector.detect_blackouts(indexed_df)
    rendezvous_df, _ = detector.detect_rendezvous_transshipment(indexed_df, h3_col=h3_col)
    audited_df = detector.audit_kinematic_velocity(indexed_df)
    hex_density = indexer.get_hex_density(indexed_df, h3_col=h3_col)
    
    if len(rendezvous_df) > 0:
        rendezvous_df['incident_label'] = [
            f"🚨 STS TRANSFER: {r['v1_name']} & {r['v2_name']} ({r['duration_minutes']}m)"
            for _, r in rendezvous_df.iterrows()
        ]
        
    return indexed_df, blackouts_df, rendezvous_df, audited_df, hex_density

def main():
    # -------------------------------------------------------------
    # 1. State Management & Navigation Defaults
    # -------------------------------------------------------------
    if 'selected_country' not in st.session_state:
        st.session_state['selected_country'] = "Oman"
    if 'map_center' not in st.session_state:
        st.session_state['map_center'] = [58.15, 24.85]
    if 'map_zoom' not in st.session_state:
        st.session_state['map_zoom'] = 6.8
    if 'map_pitch' not in st.session_state:
        st.session_state['map_pitch'] = 30.0

    # -------------------------------------------------------------
    # 2. Sidebar Navigation & Google Maps Interface Controls
    # -------------------------------------------------------------
    st.sidebar.markdown("### 🗺️ GOOGLE MAPS CONTROLLER")
    st.sidebar.caption("Sovereign Maritime Borders & Dark Fleet Telemetry")
    st.sidebar.markdown("---")

    # Basemap Selector
    st.sidebar.markdown("#### 🌍 Google Map Layer Style")
    basemap_choice = st.sidebar.selectbox(
        "Choose Map Base Interface:",
        [
            "Google Maps - Satellite Hybrid",
            "Google Maps - Standard Roadmap",
            "Google Maps - Physical Terrain",
            "Google Maps - Pure Satellite",
            "Dark Tactical Ocean (CartoDB)"
        ],
        index=0,
        help="Select between official Google Maps Satellite Hybrid, Roadmap, Terrain or Dark Tactical ocean maps."
    )

    # Country Sea Border Navigator
    st.sidebar.markdown("---")
    st.sidebar.markdown("#### ⚓ Country Sea Border Navigator")
    
    # Region filter
    all_regions = ["All Global Oceans"] + sorted(list(set(c["region"] for c in MARITIME_COUNTRIES.values())))
    selected_region = st.sidebar.selectbox("Filter Maritime Region:", all_regions, index=0)
    
    # Country filter based on region
    if selected_region == "All Global Oceans":
        avail_countries = sorted(list(MARITIME_COUNTRIES.keys()))
    else:
        avail_countries = sorted([k for k, v in MARITIME_COUNTRIES.items() if v["region"] == selected_region])

    default_idx = avail_countries.index(st.session_state['selected_country']) if st.session_state['selected_country'] in avail_countries else 0
    chosen_country = st.sidebar.selectbox(
        "Select Sovereign Country Sea Border:",
        avail_countries,
        index=default_idx
    )
    
    # Update navigation state if country changed
    if chosen_country != st.session_state['selected_country']:
        st.session_state['selected_country'] = chosen_country
        country_meta = MARITIME_COUNTRIES[chosen_country]
        st.session_state['map_center'] = country_meta['center']
        st.session_state['map_zoom'] = country_meta['zoom']

    # Map Visual Layer Toggles
    st.sidebar.markdown("---")
    st.sidebar.markdown("#### 🛰️ Sovereign Maritime & AIS Layers")
    show_eez_borders = st.sidebar.checkbox("200 NM Sovereign EEZ Sea Borders", value=True)
    show_chokepoints = st.sidebar.checkbox("Strategic Maritime Straits & Chokepoints", value=True)
    show_hex_grid = st.sidebar.checkbox("Uber H3 Spatial Hex Density (Res 7)", value=True)
    show_tracks = st.sidebar.checkbox("Vessel Navigation Trajectories", value=True)
    show_vessel_pings = st.sidebar.checkbox("Active Fleet Pings", value=True)
    show_anomalies = st.sidebar.checkbox("Flagged Clandestine STS Rendezvous", value=True)
    show_blackouts = st.sidebar.checkbox("AIS Transponder Blackout Vectors", value=True)

    # Spatial & Kinematic Thresholds
    with st.sidebar.expander("⚙️ Algorithmic Detection Parameters"):
        h3_res = st.slider("H3 Resolution", min_value=5, max_value=9, value=7)
        max_drift_speed = st.slider("Max Drift SOG (knots)", min_value=0.5, max_value=3.0, value=1.5, step=0.1)
        min_rendezvous_dur = st.slider("Min Rendezvous Duration (mins)", min_value=30, max_value=180, value=90, step=10)
        max_heading_delta = st.slider("Max Parallel Heading Delta (°)", min_value=10, max_value=60, value=30, step=5)
        blackout_threshold = st.slider("Blackout Gap Threshold (mins)", min_value=45, max_value=240, value=90, step=15)

    # -------------------------------------------------------------
    # 3. Data Ingestion & Backend Detection
    # -------------------------------------------------------------
    data_path = os.path.join('data', 'raw_ais_telemetry.csv')
    if not os.path.exists(data_path):
        st.warning("Generating synthetic AIS telemetry dataset...")
        import generate_ais_data
        generate_ais_data.generate_synthetic_ais()

    df, blackouts_df, rendezvous_df, audited_df, hex_density = run_cached_pipeline(
        data_path, h3_res, blackout_threshold, max_drift_speed, min_rendezvous_dur, max_heading_delta
    )
    indexer = H3Indexer(resolution=h3_res)
    h3_col = f'h3_res{h3_res}'

    # -------------------------------------------------------------
    # 4. Main Interface: Google Maps Style Navigation HUD
    # -------------------------------------------------------------
    st.markdown("""
    <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;'>
        <div>
            <h1 style='margin: 0; font-size: 1.85rem; color: #38bdf8; font-weight: 900;'>
                ⚓ MARITIME AIS TELEMETRY & SOVEREIGN SEA BORDER ENGINE
            </h1>
            <p style='margin: 4px 0 0 0; color: #cbd5e1; font-size: 0.95rem; font-weight: 500;'>
                Google Maps Dynamic Geospatial Controller • 200 NM Exclusive Economic Zones (EEZ) • Dark Fleet Detection
            </p>
        </div>
        <div>
            <span style='background: #1e3a8a; border: 1.5px solid #3b82f6; color: #ffffff; font-size: 0.82rem; font-weight: 800; padding: 6px 16px; border-radius: 9999px; letter-spacing: 0.05em;'>
                ● GOOGLE TILES CONNECTED
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Quick Navigation Chips Bar (Google Maps Style)
    st.markdown("<h4 style='color: #ffffff; font-weight: 800; margin-top: 10px; margin-bottom: 8px;'>🚀 Quick Maritime Sea Border & Strait Jumps:</h4>", unsafe_allow_html=True)
    quick_cols = st.columns(8)
    
    quick_destinations = [
        ("🇴🇲 Oman EEZ", "Oman"),
        ("🇮🇳 India EEZ", "India"),
        ("🇮🇷 Iran Waters", "Iran"),
        ("🇦🇪 UAE Coast", "United Arab Emirates"),
        ("🇸🇬 Singapore Strait", "Singapore"),
        ("🇨🇳 China Sea", "China"),
        ("🇬🇧 English Channel", "United Kingdom"),
        ("🚨 Anomaly Zone", "Oman") # Focuses on Dark Fleet incident
    ]
    
    for idx, (label, target_c) in enumerate(quick_destinations):
        with quick_cols[idx]:
            if st.button(label, key=f"quick_btn_{idx}", use_container_width=True):
                st.session_state['selected_country'] = target_c
                if label == "🚨 Anomaly Zone" and len(rendezvous_df) > 0:
                    st.session_state['map_center'] = [rendezvous_df['center_lon'].iloc[0], rendezvous_df['center_lat'].iloc[0]]
                    st.session_state['map_zoom'] = 8.8
                    st.session_state['map_pitch'] = 45.0
                else:
                    c_data = MARITIME_COUNTRIES[target_c]
                    st.session_state['map_center'] = c_data['center']
                    st.session_state['map_zoom'] = c_data['zoom']
                    st.session_state['map_pitch'] = 30.0
                st.rerun()

    # Active Country Sovereign Sea Border Profile Card
    current_c = st.session_state['selected_country']
    c_info = MARITIME_COUNTRIES.get(current_c, MARITIME_COUNTRIES["Oman"])
    
    st.markdown(f"""
    <div class='country-badge'>
        <div style='display: flex; justify-content: space-between; align-items: center;'>
            <div>
                <span style='font-size: 1.25rem; font-weight: 900; color: #ffffff;'>
                    SOVEREIGN SEA BORDER: {current_c.upper()}
                </span>
                <span style='margin-left: 12px; font-size: 0.95rem; color: #93c5fd; font-weight: 600;'>
                    • Sea Basin: <b style='color: #ffffff;'>{c_info['sea']}</b> ({c_info['region']})
                </span>
            </div>
            <div style='font-size: 0.85rem; color: #93c5fd; font-family: monospace; font-weight: 700;'>
                Coordinates: {st.session_state['map_center'][1]:.2f}°N, {st.session_state['map_center'][0]:.2f}°E | Zoom: {st.session_state['map_zoom']}
            </div>
        </div>
        <div style='display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 10px; font-size: 0.88rem; color: #f8fafc;'>
            <div><b style='color: #60a5fa;'>Coastline Length:</b> {c_info['coastline_km']:,} km</div>
            <div><b style='color: #60a5fa;'>Sovereign EEZ Area:</b> {c_info['eez_area_sqkm']:,} km²</div>
            <div><b style='color: #60a5fa;'>Territorial Limits:</b> {c_info['territorial_limit']}</div>
            <div><b style='color: #60a5fa;'>Strategic Chokepoints:</b> {', '.join(c_info['chokepoints'][:2])}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # -------------------------------------------------------------
    # 5. PyDeck Google Maps & Maritime Border Rendering Engine
    # -------------------------------------------------------------
    deck_layers = []

    # Map Base Configuration
    if basemap_choice == "Google Maps - Satellite Hybrid":
        tile_url = "https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}"
        map_style = None
    elif basemap_choice == "Google Maps - Standard Roadmap":
        tile_url = "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}"
        map_style = None
    elif basemap_choice == "Google Maps - Physical Terrain":
        tile_url = "https://mt1.google.com/vt/lyrs=p&x={x}&y={y}&z={z}"
        map_style = None
    elif basemap_choice == "Google Maps - Pure Satellite":
        tile_url = "https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}"
        map_style = None
    else: # Dark Tactical Ocean
        tile_url = None
        map_style = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"

    # Layer 0: Google Maps Tile Layer
    if tile_url is not None:
        google_tile_layer = pdk.Layer(
            "TileLayer",
            data=tile_url,
            min_zoom=0,
            max_zoom=19,
            tile_size=256,
            pickable=False
        )
        deck_layers.append(google_tile_layer)

    # Layer 1: Country-Side Sea Borders (200 NM Exclusive Economic Zones)
    if show_eez_borders:
        border_records = get_all_border_paths()
        eez_path_layer = pdk.Layer(
            "PathLayer",
            data=border_records,
            get_path="path",
            get_color="color",
            get_width="width",
            width_min_pixels=2,
            pickable=True,
            auto_highlight=True
        )
        deck_layers.append(eez_path_layer)

        # Highlight Selected Country's Sea Border in bright Gold/Cyan
        if current_c in MARITIME_COUNTRIES:
            selected_path = [{
                "path": c_info["border_line"],
                "color": [255, 230, 0, 255], # Glowing Yellow
                "width": 300,
                "label": f"{current_c} Sovereign EEZ Frontier"
            }]
            selected_border_layer = pdk.Layer(
                "PathLayer",
                data=selected_path,
                get_path="path",
                get_color="color",
                get_width="width",
                width_min_pixels=4,
                pickable=True
            )
            deck_layers.append(selected_border_layer)

    # Layer 2: Strategic Maritime Chokepoints & Straits
    if show_chokepoints:
        chokepoints_data = get_chokepoint_data()
        chokepoints_layer = pdk.Layer(
            "ScatterplotLayer",
            data=chokepoints_data,
            get_position="coords",
            get_radius=8000,
            get_fill_color=[249, 115, 22, 230], # Vibrant Orange
            get_line_color=[255, 255, 255, 255],
            line_width_min_pixels=2,
            stroked=True,
            pickable=True
        )
        choke_text_layer = pdk.Layer(
            "TextLayer",
            data=chokepoints_data,
            get_position="coords",
            get_text="name",
            get_color=[255, 255, 255, 240],
            get_size=13,
            get_alignment_baseline="'bottom'",
            get_pixel_offset=[0, -12]
        )
        deck_layers.extend([chokepoints_layer, choke_text_layer])

    # Layer 3: Uber H3 Resolution 7 Hexagonal Density Heat Grid
    if show_hex_grid and len(hex_density) > 0:
        max_c = hex_density['count'].max()
        hex_data = hex_density.copy()
        hex_data['color'] = [
            [0, int(150 + 105 * (c / max_c)), 255, 60] for c in hex_data['count']
        ]
        hex_layer = pdk.Layer(
            "PolygonLayer",
            data=hex_data,
            get_polygon="polygon",
            get_fill_color="color",
            get_line_color=[0, 200, 255, 90],
            get_line_width=20,
            pickable=True,
            auto_highlight=True,
        )
        deck_layers.append(hex_layer)

    # Layer 4: Fleet Trajectory Paths
    if show_tracks:
        paths_data = []
        for mmsi, group in df.groupby('mmsi'):
            group_sorted = group.sort_values('timestamp')
            is_dark = (mmsi in [999111001, 999111002])
            coords = [[lon, lat] for lon, lat in zip(group_sorted['lon'], group_sorted['lat'])]
            if len(coords) > 1:
                paths_data.append({
                    'mmsi': mmsi,
                    'path': coords,
                    'color': [239, 68, 68, 220] if is_dark else [56, 189, 248, 80],
                    'width': 80 if is_dark else 20
                })
        path_layer = pdk.Layer(
            "PathLayer",
            data=paths_data,
            get_path="path",
            get_color="color",
            get_width="width",
            width_min_pixels=1,
            pickable=True
        )
        deck_layers.append(path_layer)

    # Layer 5: Active Vessel Markers
    if show_vessel_pings:
        normal_pings = df[~df['mmsi'].isin([999111001, 999111002])].sample(min(len(df), 2500), random_state=42)
        pings_layer = pdk.Layer(
            "ScatterplotLayer",
            data=normal_pings,
            get_position=["lon", "lat"],
            get_radius=350,
            get_fill_color=[16, 185, 129, 160], # Sea Green
            pickable=True
        )
        deck_layers.append(pings_layer)

    # Layer 6: Transponder Blackout Vector Arc
    if show_blackouts and len(blackouts_df) > 0:
        arc_data = []
        for _, row in blackouts_df.iterrows():
            arc_data.append({
                'source': [row['last_lon'], row['last_lat']],
                'target': [row['reappear_lon'], row['reappear_lat']],
                'mmsi': row['mmsi'],
                'duration': row['duration_minutes']
            })
        arc_layer = pdk.Layer(
            "ArcLayer",
            data=arc_data,
            get_source_position="source",
            get_target_position="target",
            get_source_color=[245, 158, 11, 240], # Amber
            get_target_color=[239, 68, 68, 240],   # Red
            get_width=5,
            pickable=True
        )
        deck_layers.append(arc_layer)

    # Layer 7: Clandestine STS Encounter Node
    if show_anomalies and len(rendezvous_df) > 0:
        encounter_layer = pdk.Layer(
            "ScatterplotLayer",
            data=rendezvous_df,
            get_position=["center_lon", "center_lat"],
            get_radius=2200,
            get_fill_color=[239, 68, 68, 240], # Bright Red
            get_line_color=[255, 255, 255, 255],
            line_width_min_pixels=3,
            stroked=True,
            pickable=True
        )
        anomaly_text_layer = pdk.Layer(
            "TextLayer",
            data=rendezvous_df,
            get_position=["center_lon", "center_lat"],
            get_text="incident_label",
            get_color=[255, 255, 255, 255],
            get_size=15,
            get_alignment_baseline="'bottom'",
            get_pixel_offset=[0, -30]
        )
        deck_layers.extend([encounter_layer, anomaly_text_layer])

    # Construct Dynamic ViewState
    view_state = pdk.ViewState(
        latitude=st.session_state['map_center'][1],
        longitude=st.session_state['map_center'][0],
        zoom=st.session_state['map_zoom'],
        pitch=st.session_state['map_pitch'],
        bearing=0
    )

    # Deck.gl Map Assembly with Google Maps Interface Tooltips
    deck = pdk.Deck(
        layers=deck_layers,
        initial_view_state=view_state,
        map_style=map_style,
        tooltip={
            "html": """
            <div style="background: #0f172a; border: 1px solid #38bdf8; border-radius: 6px; padding: 8px 12px; color: #f8fafc; font-size: 12px; line-height: 1.4;">
                <b>{country} {name} {vessel_name}</b><br/>
                <span style="color: #94a3b8;">{sea} {desc}</span><br/>
                <span style="color: #38bdf8;">{label}</span>
                <span style="color: #f87171;">{threat_level}</span>
                <span style="color: #4ade80;">{sog} kts | {cog}° | H3: {h3_res7}</span>
            </div>
            """,
            "style": {"backgroundColor": "transparent"}
        }
    )

    # Render Map
    st.pydeck_chart(deck, use_container_width=True)

    # -------------------------------------------------------------
    # 6. Global Maritime Border Directory & Dark Fleet Intelligence
    # -------------------------------------------------------------
    tab_borders, tab_sts, tab_blackouts, tab_audit, tab_export = st.tabs([
        "🌊 Sovereign Sea Borders Directory",
        "🚨 Clandestine STS Transfers",
        "📡 Transponder Blackouts",
        "⚡ Kinematic Velocity Audit",
        "📄 Export Telemetry & Sovereign Boundaries"
    ])

    with tab_borders:
        st.markdown("#### Global Country Sea Borders & Exclusive Economic Zones (EEZ)")
        
        # Format table of all registered country sea borders
        border_table = []
        for country, d in MARITIME_COUNTRIES.items():
            border_table.append({
                "Country": country,
                "Region": d["region"],
                "Sea Basin": d["sea"],
                "Coastline (km)": d["coastline_km"],
                "EEZ Area (km²)": d["eez_area_sqkm"],
                "Territorial Limit": d["territorial_limit"],
                "Strategic Chokepoints": ", ".join(d["chokepoints"])
            })
        border_df = pd.DataFrame(border_table)
        st.dataframe(border_df, use_container_width=True)

        st.markdown("#### Strategic Global Maritime Chokepoints & Straits")
        choke_df = pd.DataFrame(STRATEGIC_CHOKEPOINTS)
        st.dataframe(choke_df, use_container_width=True)

    with tab_sts:
        st.markdown("#### Confirmed Clandestine Rendezvous (Ship-to-Ship Transshipment)")
        if len(rendezvous_df) == 0:
            st.info("No clandestine encounters matching threshold criteria.")
        else:
            for _, r in rendezvous_df.iterrows():
                st.markdown(f"""
                <div class='metric-card-alert'>
                    <div style='display: flex; justify-content: space-between; align-items: center;'>
                        <h3 style='margin: 0; color: #f87171;'>INCIDENT {r['incident_id']} - {r['anomaly_type']}</h3>
                        <span style='background: #dc2626; color: white; padding: 3px 10px; border-radius: 9999px; font-size: 0.75rem; font-weight: 700;'>
                            CONFIDENCE: {int(r['confidence_score']*100)}%
                        </span>
                    </div>
                    <div style='display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 12px; font-size: 0.85rem;'>
                        <div><b>Dark Tanker:</b> {r['v1_name']} ({r['v1_mmsi']})</div>
                        <div><b>Partner Vessel:</b> {r['v2_name']} ({r['v2_mmsi']})</div>
                        <div><b>Rendezvous Duration:</b> {r['duration_minutes']} mins</div>
                        <div><b>Uber H3 Cell (Res {h3_res}):</b> <code>{r['h3_cell']}</code></div>
                        <div><b>Mean Drift Speed:</b> {r['avg_drift_speed_knots']} kts</div>
                        <div><b>Inter-Vessel Proximity:</b> {r['min_distance_meters']} m</div>
                        <div><b>Heading Delta:</b> {r['avg_heading_delta_deg']}° (Parallel)</div>
                        <div><b>Geographic Center:</b> {r['center_lat']:.4f}°N, {r['center_lon']:.4f}°E</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            st.dataframe(rendezvous_df, use_container_width=True)

    with tab_blackouts:
        st.markdown("#### AIS Transponder Blackout Audit")
        if len(blackouts_df) == 0:
            st.info("No AIS transponder silence events exceeding the threshold.")
        else:
            st.dataframe(blackouts_df, use_container_width=True)

    with tab_audit:
        st.markdown("#### ⚡ Kinematic Haversine Velocity & Jump Audit")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-label'>⚡ Max Implied Velocity Recorded</div>
                <div class='metric-val'>{audited_df['implied_speed_knots'].max():.1f} kts</div>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class='metric-card'>
                <div class='metric-label'>⚓ Mean Fleet Speed Over Ground</div>
                <div class='metric-val'>{audited_df['sog'].mean():.1f} kts</div>
            </div>
            """, unsafe_allow_html=True)
            
        audit_display = audited_df[['mmsi', 'vessel_name', 'timestamp', 'sog', 'displacement_nm', 'dt_hours', 'implied_speed_knots', 'is_spoofed_speed']].head(60).copy()
        audit_display['displacement_nm'] = audit_display['displacement_nm'].round(3)
        audit_display['dt_hours'] = audit_display['dt_hours'].round(3)
        audit_display['implied_speed_knots'] = audit_display['implied_speed_knots'].round(2)
        st.dataframe(audit_display, use_container_width=True)

    with tab_export:
        st.markdown("#### Telemetry & Sovereign Sea Border Export")
        c1, c2 = st.columns(2)
        with c1:
            csv_data = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Ingested AIS Telemetry (CSV)",
                data=csv_data,
                file_name="maritime_ais_telemetry.csv",
                mime="text/csv",
                use_container_width=True
            )
        with c2:
            borders_csv = pd.DataFrame(border_table).to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Sovereign Sea Borders Directory (CSV)",
                data=borders_csv,
                file_name="country_sovereign_sea_borders.csv",
                mime="text/csv",
                use_container_width=True
            )

if __name__ == '__main__':
    main()
