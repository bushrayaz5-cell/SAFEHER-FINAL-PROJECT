import os
import requests
import streamlit as st
from urllib.parse import quote

API_URL = os.getenv("SAFEHER_API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(page_title="SafeHer AI | Smart Route Planner", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
.stApp { background: #ffffff; color: #3f3440; }
[data-testid="stHeader"] { background: rgba(255,255,255,0.9); }
.block-container { padding-top: 1.3rem; padding-bottom: 2rem; max-width: 1500px; }
section[data-testid="stSidebar"] { background: #fff7fa; border-right: 1px solid #f7dce7; }
h1, h2, h3 { color: #9d174d !important; }
p, label, .stCaption { color: #66515d; }
.hero { background: #fff6f9; border: 1px solid #f7dce7; border-radius: 20px; padding: 22px 26px; margin-bottom: 16px; }
.hero-title { color: #9d174d; font-size: 30px; font-weight: 800; margin: 0; }
.hero-sub { color: #765b69; margin-top: 5px; }
[data-testid="stMetric"] { background: #fff8fb; border: 1px solid #f5dce6; border-radius: 15px; padding: 14px; }
.stButton button, .stFormSubmitButton button { background: #d98eaa; color: white; border: 0; border-radius: 11px; font-weight: 700; min-height: 42px; }
.stButton button:hover, .stFormSubmitButton button:hover { background: #c87998; color: white; }
[data-testid="stForm"] { border: 1px solid #f5dce6; border-radius: 16px; padding: 18px; }
[data-testid="stExpander"] { border: 1px solid #f5dce6; border-radius: 12px; }
.map-note { background: #fff8fb; border-left: 4px solid #d98eaa; padding: 10px 14px; border-radius: 8px; color: #66515d; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("# 🛡️ SafeHer AI")
    st.caption("Smart route planning & safety support")
    st.divider()
    st.markdown("### Plan your journey")
    with st.form("map_route_form"):
        origin = st.text_input("Starting point", "University Road, Karachi")
        destination = st.text_input("Destination", "Gulshan-e-Iqbal, Karachi")
        submitted = st.form_submit_button("Show route on map", use_container_width=True)
    st.divider()
    st.caption("Map data: OpenStreetMap")
    st.caption("Routing: OSRM public demo API")

st.markdown(
    '<div class="hero"><p class="hero-title">SafeHer AI</p>'
    '<div class="hero-sub">AI-powered women safety assistant and map-based route planner</div></div>',
    unsafe_allow_html=True,
)

map_tab, safety_tab, chat_tab, docs_tab = st.tabs([
    "🗺️ Live Map Planner", "🛡️ Safety Analysis", "💬 AI Assistant", "📄 Safety Documents"
])

if "map_route_data" not in st.session_state:
    st.session_state.map_route_data = None
if "safety_result" not in st.session_state:
    st.session_state.safety_result = None

if submitted:
    if not origin.strip() or not destination.strip():
        st.error("Please enter both locations.")
    else:
        st.session_state.safety_result = None
        try:
            with st.spinner("Finding locations and road route..."):
                response = requests.post(
                    f"{API_URL}/map-route",
                    json={"origin": origin, "destination": destination},
                    timeout=100,
                )
                response.raise_for_status()
                st.session_state.map_route_data = response.json()
            st.success("Road route loaded on the map.")
            # Keep safety analysis separate because it still uses synthetic sample data.
            try:
                safety_response = requests.post(
                    f"{API_URL}/analyze",
                    json={"origin": origin, "destination": destination, "travel_time": "Not specified"},
                    timeout=180,
                )
                safety_response.raise_for_status()
                st.session_state.safety_result = safety_response.json()
            except requests.RequestException as safety_exc:
                st.warning(f"Map loaded, but AI safety analysis could not run: {safety_exc}")
                res = safety_exc.response
                st.session_state.safety_error = res.text if res is not None else str(safety_exc)
        except requests.HTTPError as exc:
            try:
                detail = exc.response.json().get("detail", str(exc))
            except Exception:
                detail = str(exc)
            st.error(f"Could not load route: {detail}")
        except requests.RequestException as exc:
            st.error(f"Could not connect to SafeHer backend: {exc}. Start FastAPI first.")

# DEMO values only: not real safety data
DEMO_SAFETY = {
    "Route A": {"Public Places": True, "Network": True, "Police Station": True,
                "Low Risk": True, "Lighting": True},
    "Route B": {"Public Places": False, "Network": False, "Police Station": False,
                "Low Risk": False, "Lighting": False},
}

@st.cache_data(ttl=600, show_spinner=False)
def get_two_routes(start_lon, start_lat, end_lon, end_lat):
    def fetch(points):
        path = ";".join(f"{lon},{lat}" for lon, lat in points)
        response = requests.get(
            f"https://router.project-osrm.org/route/v1/driving/{path}",
            params={"alternatives": "true", "overview": "full", "geometries": "geojson"},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["routes"]

    start, end = (start_lon, start_lat), (end_lon, end_lat)
    routes = fetch([start, end])[:2]

    # If OSRM gives only one route, try going through a point on either side
    if len(routes) < 2:
        for side in (0.25, -0.25):
            via = (
                (start_lon + end_lon) / 2 + (end_lat - start_lat) * side,
                (start_lat + end_lat) / 2 - (end_lon - start_lon) * side,
            )
            try:
                other = fetch([start, via, end])[0]
            except requests.RequestException:
                continue
            if 200 < abs(other["distance"] - routes[0]["distance"]) < routes[0]["distance"] * 0.4:
                routes.append(other)
                break

    # As in your example: A = longer time, B = shorter time
    return sorted(routes, key=lambda r: r["duration"], reverse=True)


with map_tab:
    st.subheader("Your Journey Map")
    data = st.session_state.map_route_data
    routes = []

    if data:
        start, end = data["origin"], data["destination"]
        try:
            routes = get_two_routes(start["lon"], start["lat"], end["lon"], end["lat"])
        except requests.RequestException as exc:
            st.error(f"Could not load routes: {exc}")
    else:
        st.info("Enter your starting point and destination from the sidebar.")

    if routes:
        import pydeck as pdk

        named = list(zip(["Route A", "Route B"], routes))
        best = max(named, key=lambda item: (
            sum(DEMO_SAFETY[item[0]].values()), -item[1]["duration"]
        ))[0]

        st.warning("Safety indicators are DEMO data, not real. Do not rely on them for travel.")

        for name, route in named:
            star = " ⭐ Best (demo)" if name == best and len(named) > 1 else ""
            st.markdown(f"### {name}{star}")
            st.write(
                f"Est. time: **{route['duration'] / 60:.0f} mins** | "
                f"Distance: **{route['distance'] / 1000:.2f} km**"
            )
            for column, (label, good) in zip(st.columns(5), DEMO_SAFETY[name].items()):
                if good:
                    column.success(f"🟢 {label}")
                else:
                    column.error(f"🔴 {label}")

        if len(named) > 1:
            st.success(f"Choose {best} for safety (based on demo indicators only).")
        else:
            st.info("No second route was found for these locations.")

        import json

        # Best route is drawn last so it stays on top
        lines = [
            {"name": name, "geometry": route["geometry"],
             "color": "#00a050" if name == best else "#dc283c"}
            for name, route in sorted(named, key=lambda item: item[0] == best)
        ]

        map_html = """
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
        <script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
        <div id="map" style="height:530px"></div>
        <script>
          const map = L.map("map");
            L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                      {attribution: "© OpenStreetMap contributors",
                       referrerPolicy: "strict-origin-when-cross-origin"}).addTo(map);
          const group = L.featureGroup().addTo(map);
          __LINES__.forEach(r =>
            L.geoJSON(r.geometry, {style: {color: r.color, weight: 6}})
             .bindTooltip(r.name, {sticky: true}).addTo(group));
          function mark(position, text, color) {
            L.circleMarker(position, {radius: 9, color: color, fillOpacity: 1})
             .bindTooltip(text, {permanent: true, direction: "top"}).addTo(group);
          }
          mark(__START__, "START", "#005aff");
          mark(__END__, "END", "#141414");
          map.fitBounds(group.getBounds(), {padding: [30, 30]});
        </script>
        """
        map_html = (
            map_html.replace("__LINES__", json.dumps(lines))
            .replace("__START__", json.dumps([start["lat"], start["lon"]]))
            .replace("__END__", json.dumps([end["lat"], end["lon"]]))
        )

        if hasattr(st, "iframe"):
            st.iframe(map_html, height=550)
        else:
            import streamlit.components.v1 as components
            components.html(map_html, height=550)

with safety_tab:
    st.subheader("AI safety analysis")
    st.warning(
        "The road route and estimated time come from a routing API. Safety scores and emergency "
        "facilities below are illustrative demo data, not verified real-world safety information."
    )
    safety = st.session_state.safety_result

    def is_yes(value):
        if value is None:
            return None
        if isinstance(value, str):
            return value.strip().lower() in ("yes", "true", "available", "good", "strong")
        return bool(value)

    def at_least_50(value):
        return None if value is None else value >= 50

    def light(column, label, status, good_text, bad_text):
        with column:
            if status is None:
                st.info(f"⚪ **{label}**\n\nNo data")
            elif status:
                st.success(f"🟢 **{label}**\n\n{good_text}")
            else:
                st.error(f"🔴 **{label}**\n\n{bad_text}")

    if safety:
        routes = safety.get("routes") or safety.get("analysis") or []

        # Best route = lowest risk score
        scored = [r for r in routes if r.get("risk_score") is not None]
        best = min(scored, key=lambda r: r["risk_score"]) if scored else None

        if best:
            message = (
                f"⭐ Best route (demo data): **{best['name']}** "
                f"with the lowest risk score of {best['risk_score']}"
            )
            if best["risk_score"] < 50:
                st.success(message)
            else:
                st.warning(message + ". Its risk is still high.")
        elif routes:
            st.info("Best route cannot be selected because risk scores are missing.")

        if routes:
            st.markdown("### Route Safety Indicators")

        for route in routes:
            star = " ⭐ Best" if route is best else ""
            st.markdown(f"#### {route['name']}{star}")

            score = route.get("risk_score")
            low_risk = None if score is None else score < 50
            cols = st.columns(5)

            light(cols[0], "Public Places", at_least_50(route.get("public_activity")), "Available", "Not enough")
            light(cols[1], "Network", is_yes(route.get("network")), "Available", "Not available")
            light(cols[2], "Police Station", is_yes(route.get("police_station")), "Available", "Not available")
            light(cols[3], "Risk", low_risk, "Low", "High")
            light(cols[4], "Lighting", at_least_50(route.get("lighting")), "Good", "Poor")

        st.markdown("### AI route review")
        st.write(safety.get("report", "No analysis returned."))
        with st.expander("Emergency facility demo placeholders"):
            st.json(safety.get("facilities", {}))
    else:
        st.info("Plan a route first to load the illustrative safety analysis.")


with chat_tab:
    st.subheader("Ask SafeHer AI")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None

    # Show chat history
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    # Process question after showing it
    if st.session_state.pending_question:
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = requests.post(
                        f"{API_URL}/chat",
                        json={"question": st.session_state.pending_question},
                        timeout=180
                    )
                    response.raise_for_status()
                    answer = response.json().get(
                        "answer", "No answer returned."
                    )
                except requests.RequestException as exc:
                    answer = f"Sorry, an error occurred: {exc}"

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": answer
        })

        st.session_state.pending_question = None
        st.rerun()

    # Message box at the bottom
    with st.form("chat_form", clear_on_submit=True):
        col1, col2 = st.columns([8, 1])

        with col1:
            question = st.text_input(
                "Message",
                placeholder="Ask me anything...",
                label_visibility="collapsed"
            )

        with col2:
            send = st.form_submit_button("➤")

    if send and question.strip():
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        st.session_state.pending_question = question
        st.rerun()


with docs_tab:
    st.subheader("Upload safety documents")
    st.caption("You can upload multiple safety PDF files.")

    pdf_files = st.file_uploader(
        "Choose safety PDF files",
        type=["pdf"],
        accept_multiple_files=True
    )

    if st.button("Upload and index PDFs"):
        if not pdf_files:
            st.warning("Choose at least one PDF first.")
        else:
            for pdf in pdf_files:
                try:
                    with st.spinner(f"Processing {pdf.name}..."):
                        response = requests.post(
                            f"{API_URL}/ingest",
                            files={
                                "file": (
                                    pdf.name,
                                    pdf.getvalue(),
                                    "application/pdf"
                                )
                            },
                            timeout=300
                        )

                        response.raise_for_status()
                        result = response.json()

                    st.success(f"{pdf.name} uploaded successfully!")
                    st.write(
                        f"Pages added: {result.get('pages_added', 0)}"
                    )

                except requests.RequestException as exc:
                    st.error(f"Failed to upload {pdf.name}: {exc}")
