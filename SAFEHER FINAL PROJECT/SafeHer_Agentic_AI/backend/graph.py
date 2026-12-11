"""LangGraph multi-agent route workflow."""
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from core.settings import GROQ_API_KEY, GROQ_MODEL
from core.safety import calculate_risk_score
from backend.mcp_client import call_safeher_tool


class RouteState(TypedDict, total=False):
    origin: str
    destination: str
    travel_time: str
    route_data: dict
    analysis: list
    facilities: dict
    report: str


def get_llm():
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY missing. Add it to .env before running SafeHer.")
    return ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0.2)


async def route_planner(state: RouteState):
    data = await call_safeher_tool(
        "get_route_options",
        {"origin": state["origin"], "destination": state["destination"], "travel_time": state["travel_time"]},
    )
    return {"route_data": data}


async def safety_analyst(state: RouteState):
    routes = state["route_data"].get("routes", [])
    results = []
    for route in routes:
        score = calculate_risk_score(
            route["incident_risk"], route["lighting"],
            route["public_activity"], route["emergency_access"],
        )
        results.append({**route, **score})
    facilities = await call_safeher_tool(
        "get_emergency_facilities", {"area": state["destination"]}
    )
    return {"analysis": results, "facilities": facilities}


async def route_reviewer(state: RouteState):
    routes = state.get("analysis", [])
    if not routes:
        return {"report": "No route data was returned."}
    best = min(routes, key=lambda item: item["risk_score"])
    prompt = [
        SystemMessage(content=(
            "You are the SafeHer route reviewer. Use only the supplied data. "
            "Never describe any route as completely safe. State clearly that all route "
            "and facility information is synthetic demonstration data, not real-time. "
            "Do not invent roads, police stations, hospitals, or emergency numbers."
            "Write the entire safety analysis report in simple English only."
            "Do not use Urdu or Roman Urdu."
            "Give wording and description in proper english"
        )),
        HumanMessage(content=(
            f"Journey: {state['origin']} to {state['destination']} at {state['travel_time']}. "
            f"Route analysis: {routes}. Facility placeholders: {state.get('facilities')}. "
            f"Lowest calculated score is {best['risk_score']} for {best['name']}. "
            "Write a concise comparison and explain limitations."
        )),
    ]
    response = await get_llm().ainvoke(prompt)
    return {"report": response.content}


def build_route_graph():
    graph = StateGraph(RouteState)
    graph.add_node("route_planner", route_planner)
    graph.add_node("safety_analyst", safety_analyst)
    graph.add_node("route_reviewer", route_reviewer)
    graph.set_entry_point("route_planner")
    graph.add_edge("route_planner", "safety_analyst")
    graph.add_edge("safety_analyst", "route_reviewer")
    graph.add_edge("route_reviewer", END)
    return graph.compile()


async def analyze_route(origin: str, destination: str, travel_time: str):
    app = build_route_graph()
    return await app.ainvoke({
        "origin": origin,
        "destination": destination,
        "travel_time": travel_time,
    })
