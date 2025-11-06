import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import googlemaps
import io

# -----------------------------
# 1️⃣ Load hospital data
# -----------------------------
file_path = "Malaysia Hospital.xlsx"
df = pd.read_excel(file_path)

df = df.rename(columns=lambda x: x.strip())
df.dropna(subset=["Latitude", "Longitude"], inplace=True)

# -----------------------------
# 2️⃣ Streamlit sidebar
# -----------------------------
st.sidebar.title("🏥 Hospital Route Finder")
st.sidebar.write("Select hospitals across Malaysia to calculate driving distance and time.")

api_key = st.sidebar.text_input("🔑 Google Maps API Key", type="password")
speed_input = st.sidebar.number_input("🚘 Average driving speed (km/h):", min_value=10, max_value=200, value=80)
reset = st.sidebar.button("🔄 Reset Map")

# Filter hospitals by state
states = sorted(df["State"].unique())
state_a = st.sidebar.selectbox("🌍 Select State for Hospital A:", states)
state_b = st.sidebar.selectbox("🌍 Select State for Hospital B:", states)

hospital_a = st.sidebar.selectbox("🏥 Select Hospital A:", df[df["State"] == state_a]["Hospital Name"])
hospital_b = st.sidebar.selectbox("🏥 Select Hospital B:", df[df["State"] == state_b]["Hospital Name"])

export_button = st.sidebar.button("📤 Export Route Info to Excel")

# -----------------------------
# 3️⃣ Get selected coordinates
# -----------------------------
a_row = df[df["Hospital Name"] == hospital_a].iloc[0]
b_row = df[df["Hospital Name"] == hospital_b].iloc[0]
coord_a = (a_row["Latitude"], a_row["Longitude"])
coord_b = (b_row["Latitude"], b_row["Longitude"])

# -----------------------------
# 4️⃣ Create base map
# -----------------------------
m = folium.Map(location=[4.2105, 101.9758], zoom_start=6)

for _, row in df.iterrows():
    folium.Marker(
        [row["Latitude"], row["Longitude"]],
        popup=f"{row['Hospital Name']} ({row['State']})",
        icon=folium.Icon(color="blue", icon="plus-sign"),
    ).add_to(m)

# -----------------------------
# 5️⃣ Calculate route using Google Maps (Real Driving Distance)
# -----------------------------
if api_key:
    try:
        gmaps = googlemaps.Client(key=api_key)
        directions_result = gmaps.directions(
            origin=coord_a,
            destination=coord_b,
            mode="driving"
        )

        if directions_result:
            leg = directions_result[0]["legs"][0]

            # Real driving distance
            distance_m = leg["distance"]["value"]          # in meters
            distance_km = distance_m / 1000                # in km
            distance_text = leg["distance"]["text"]
            duration_text = leg["duration"]["text"]

            # Estimated time based on user speed
            est_time_hr = distance_km / speed_input
            est_hours = int(est_time_hr)
            est_minutes = int((est_time_hr - est_hours) * 60)

            # Add markers for hospitals
            folium.Marker(coord_a, popup=f"Hospital A: {hospital_a}", icon=folium.Icon(color="green")).add_to(m)
            folium.Marker(coord_b, popup=f"Hospital B: {hospital_b}", icon=folium.Icon(color="red")).add_to(m)

            # Draw actual route using overview_polyline
            polyline = directions_result[0]['overview_polyline']['points']
            decoded_points = googlemaps.convert.decode_polyline(polyline)
            folium.PolyLine(
                [(p['lat'], p['lng']) for p in decoded_points],
                color="blue",
                weight=5,
                opacity=0.7
            ).add_to(m)

            # Display results
            st.success(f"🚗 Driving distance from **{hospital_a}** to **{hospital_b}**: **{distance_text} ({distance_km:.2f} km)**")
            st.info(f"🕒 Google-estimated time: **{duration_text}**")
            st.caption(f"📏 Based on your speed ({speed_input} km/h): {est_hours} hr {est_minutes} min")

            # Export data
            if export_button:
                output = io.BytesIO()
                route_data = pd.DataFrame({
                    "From": [hospital_a],
                    "To": [hospital_b],
                    "Distance (km)": [distance_km],
                    "Google Duration": [duration_text],
                    f"Est Time @ {speed_input} km/h": [f"{est_hours} hr {est_minutes} min"]
                })
                with pd.ExcelWriter(output, engine="openpyxl") as writer:
                    route_data.to_excel(writer, index=False, sheet_name="Route Info")
                st.download_button("⬇️ Download Route Info", data=output.getvalue(),
                                   file_name="route_info.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        else:
            st.error("No route found between the selected hospitals.")

    except Exception as e:
        st.error(f"⚠️ Error: {e}")

else:
    st.warning("Please enter your Google Maps API key in the sidebar.")

# -----------------------------
# 6️⃣ Reset or show map
# -----------------------------
if reset:
    st.experimental_rerun()

st_folium(m, width=900, height=600)

