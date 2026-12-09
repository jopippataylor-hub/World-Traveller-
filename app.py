import os
import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from supabase import create_client, Client
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="World Choice Map", page_icon="🌍", layout="wide")
st.title("🌍 World Choice Map")
st.write("Click anywhere on the world map to choose a destination. Submitted pins are shared with everyone in the same map room.")

def get_setting(name: str):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name)

SUPABASE_URL = get_setting("SUPABASE_URL")
SUPABASE_KEY = get_setting("SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    st.error("The app is not connected to Supabase yet.")
    st.markdown("Create a Supabase project, run `supabase_setup.sql` in its SQL Editor, then add these values in Streamlit → App settings → Secrets:")
    st.code('SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"\\nSUPABASE_ANON_KEY = "YOUR-SUPABASE-ANON-KEY"', language="toml")
    st.stop()

@st.cache_resource
def connect_to_supabase(url: str, key: str) -> Client:
    return create_client(url, key)

try:
    supabase = connect_to_supabase(SUPABASE_URL, SUPABASE_KEY)
except Exception as exc:
    st.error(f"Could not connect to Supabase: {exc}")
    st.stop()

with st.sidebar:
    st.header("Classroom settings")
    room = st.text_input("Map room", value="world-trip", max_chars=60,
                         help="Everyone must use exactly the same room label.")
    refresh_seconds = st.select_slider("Refresh interval", options=[2, 3, 5, 10], value=3)
    st.caption("Use a nickname or group name, not a full name. This map shares destination choices, not anyone's live physical location.")

st_autorefresh(interval=refresh_seconds * 1000, key="shared_map_refresh")

def load_pins():
    response = (supabase.table("world_map_pins")
                .select("id, room, nickname, note, latitude, longitude, created_at")
                .eq("room", room.strip())
                .order("created_at", desc=True)
                .limit(1000)
                .execute())
    return response.data or []

try:
    pins = load_pins()
except Exception as exc:
    st.error(f"Could not load shared pins: {exc}")
    st.info("Check that the SQL setup script has been run and the table policies are enabled.")
    st.stop()

st.subheader("1. Choose a place")
with st.form("pin_form"):
    c1, c2 = st.columns([1, 2])
    with c1:
        nickname = st.text_input("Nickname or group name", max_chars=40, placeholder="e.g. Blue Group")
    with c2:
        note = st.text_input("Why did you choose this place? (optional)", max_chars=180, placeholder="e.g. We want to learn about its history")
    st.caption("Click the map to place a temporary selection marker, then submit it.")
    submitted = st.form_submit_button("Share my pin", type="primary")

# Build a world map with existing participant pins.
world_map = folium.Map(location=[20, 0], zoom_start=2, min_zoom=1, max_bounds=False, control_scale=True)

for pin in pins:
    try:
        lat = float(pin["latitude"])
        lon = float(pin["longitude"])
        popup_text = (
            f"<b>{pin['nickname']}</b><br>"
            f"{pin.get('note') or ''}<br>"
            f"{lat:.4f}, {lon:.4f}"
        )
        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_text, max_width=250),
            tooltip=f"{pin['nickname']}: {pin.get('note') or 'Destination choice'}",
            icon=folium.Icon(color="red", icon="map-marker", prefix="fa"),
        ).add_to(world_map)
    except (TypeError, ValueError, KeyError):
        continue

map_result = st_folium(
    world_map,
    width=None,
    height=560,
    key=f"world_map_{room}",
    returned_objects=["last_clicked"],
)

clicked = map_result.get("last_clicked") if map_result else None
if clicked and clicked.get("lat") is not None and clicked.get("lng") is not None:
    st.session_state["chosen_lat"] = float(clicked["lat"])
    st.session_state["chosen_lon"] = float(clicked["lng"])

lat = st.session_state.get("chosen_lat")
lon = st.session_state.get("chosen_lon")
if lat is not None and lon is not None:
    st.success(f"Selected coordinates: {lat:.5f}, {lon:.5f}")
else:
    st.info("Click anywhere on the map to select a location.")

if submitted:
    if not nickname.strip():
        st.warning("Please enter a nickname or group name.")
    elif lat is None or lon is None:
        st.warning("Please click a location on the map before sharing your pin.")
    else:
        try:
            supabase.table("world_map_pins").insert({
                "room": room.strip() or "world-trip",
                "nickname": nickname.strip(),
                "note": note.strip(),
                "latitude": float(lat),
                "longitude": float(lon),
            }).execute()
            st.session_state.pop("chosen_lat", None)
            st.session_state.pop("chosen_lon", None)
            st.success("Your pin has been shared with everyone in this room.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not save your pin: {exc}")

st.divider()
st.subheader(f"2. Everyone's choices · {len(pins)} pins")
if pins:
    display = pd.DataFrame(pins)[["nickname", "note", "latitude", "longitude", "created_at"]].copy()
    display.columns = ["Participant", "Reason", "Latitude", "Longitude", "Added"]
    st.dataframe(display, use_container_width=True, hide_index=True)
else:
    st.write("No pins have been added yet. Be the first to choose a destination!")

st.caption(f"Pins refresh approximately every {refresh_seconds} seconds. All participants must use the same map-room label.")
