"""SafeHer custom MCP server. All route/facility values are synthetic demo data."""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("SafeHer Demo Tools")


@mcp.tool()
def get_route_options(origin: str, destination: str, travel_time: str) -> dict:
    """Return illustrative route options for a journey. Not live navigation data."""
    return {
        "origin": origin,
        "destination": destination,
        "travel_time": travel_time,
        "data_type": "SYNTHETIC DEMO DATA - NOT LIVE",
        "routes": [
            {
                "name": "Route A", "distance_km": 4.0, "duration_minutes": 20,
                "lighting": 75, "public_activity": 70, "emergency_access": 60, "network": True, "police_station": True, "incident_risk": 20,
            },
            {
                "name": "Route B", "distance_km": 3.2, "duration_minutes": 15,
                "lighting": 40, "public_activity": 35, "emergency_access": 30, "network": False, "police_station": False, "incident_risk": 55,
            },
        ],
    }


@mcp.tool()
def get_emergency_facilities(area: str) -> dict:
    """Return clearly labelled placeholder facilities, not real emergency locations."""
    return {
        "area": area,
        "data_type": "PLACEHOLDERS - NOT REAL LOCATIONS",
        "facilities": [
            "Sample Police Station (not a real location)",
            "Sample Hospital (not a real location)",
        ],
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
