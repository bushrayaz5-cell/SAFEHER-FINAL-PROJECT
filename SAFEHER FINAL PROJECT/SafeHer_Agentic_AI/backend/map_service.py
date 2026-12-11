"""OpenStreetMap geocoding + OSRM driving route service for SafeHer."""
import os
import time
import threading
from functools import lru_cache

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSRM_URL = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org").rstrip("/")
CONTACT = os.getenv("MAP_CONTACT_EMAIL", "")
USER_AGENT = f"SafeHerAI/1.0 (educational project; contact: {CONTACT})" if CONTACT else "SafeHerAI/1.0 (educational project)"
_session = requests.Session()
_session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
_geocode_lock = threading.Lock()
_last_geocode_time = 0.0


@lru_cache(maxsize=256)
def geocode_place(place: str):
    """Resolve a user-submitted place; cache results and throttle Nominatim requests."""
    global _last_geocode_time
    query = place.strip()
    if not query:
        raise ValueError("Please enter a location.")
    if "pakistan" not in query.lower():
        query = f"{query}, Pakistan"
    with _geocode_lock:
        wait = 1.1 - (time.monotonic() - _last_geocode_time)
        if wait > 0:
            time.sleep(wait)
        response = _session.get(
            NOMINATIM_URL,
            params={"q": query, "format": "jsonv2", "limit": 1, "addressdetails": 1},
            timeout=25,
        )
        _last_geocode_time = time.monotonic()
    response.raise_for_status()
    results = response.json()
    if not results:
        raise ValueError(f"Location not found: {place}. Try adding the area and city.")
    item = results[0]
    return {"lat": float(item["lat"]), "lon": float(item["lon"]), "display_name": item.get("display_name", place)}


def get_driving_route(origin: str, destination: str):
    """Return a road-following driving route from the OSRM demo API."""
    start = geocode_place(origin)
    end = geocode_place(destination)
    coordinates = f"{start['lon']},{start['lat']};{end['lon']},{end['lat']}"
    response = _session.get(
        f"{OSRM_URL}/route/v1/driving/{coordinates}",
        params={"overview": "full", "geometries": "geojson", "steps": "false", "alternatives": "false"},
        timeout=35,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise ValueError("No driving route was found between these locations.")
    route = payload["routes"][0]
    return {
        "origin": {**start, "label": origin},
        "destination": {**end, "label": destination},
        "geometry": route["geometry"],
        "distance_km": round(route["distance"] / 1000, 2),
        "duration_minutes": round(route["duration"] / 60),
        "route_profile": "Driving",
        "map_source": "OpenStreetMap",
        "routing_source": "OSRM public demo service",
        "notice": "This is a road route and estimated driving time, not a verified safe route or live traffic estimate.",
    }
