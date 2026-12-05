from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.schemas import Outfit, OutfitItem, StylistPreferences, StylistResponse
from app.stylist_agent import ROLE, _build_prompt, _call_gemini
from app.stylist_tools import search_wardrobe, validate_outfit_items


class StylistState(TypedDict):
    user_id: int
    occasion: str
    preferences: dict
    wardrobe_items: list
    outfit: dict | None
    attempts: int
    feedback: list
    needs_clarification: bool
    clarification_question: str | None
    error: str | None


def load_preferences(state: StylistState) -> dict:
    prefs = StylistPreferences(**state["preferences"])
    return {"preferences": prefs.model_dump(), "attempts": 0, "feedback": []}


def search_wardrobe_node(state: StylistState) -> dict:
    return {"wardrobe_items": search_wardrobe()}


def check_sufficiency(state: StylistState) -> dict:
    items = state["wardrobe_items"]
    cats = {i["category"] for i in items}
    if not items:
        return {"needs_clarification": True,
                "clarification_question": "Your wardrobe is empty. Upload some clothing first."}
    if "Dresses" not in cats and not {"Tops", "Bottoms"} <= cats:
        return {"needs_clarification": True,
                "clarification_question": "I need at least a top and bottom (or a dress). Can you add more items?"}
    return {"needs_clarification": False, "clarification_question": None}


def generate(state: StylistState) -> dict:
    prefs = StylistPreferences(**state["preferences"])
    prompt = _build_prompt(state["wardrobe_items"], state["occasion"], prefs, state["feedback"])
    outfit = _call_gemini(prompt)
    return {"outfit": outfit.model_dump(), "attempts": state["attempts"] + 1}


def validate(state: StylistState) -> dict:
    ids = [i["item_id"] for i in state["outfit"]["items"]]
    return {"feedback": validate_outfit_items(ids, state["wardrobe_items"])}


def explain(state: StylistState) -> dict:
    by_id = {i["id"]: i for i in state["wardrobe_items"]}
    outfit = state["outfit"]
    for item in outfit["items"]:  # roles come from the database, not Gemini
        item["role"] = ROLE.get(by_id[item["item_id"]]["category"], item["role"])
    return {"outfit": outfit}


def fail(state: StylistState) -> dict:
    return {
        "outfit": None,
        "needs_clarification": True,
        "clarification_question": "I couldn't build a valid outfit from your wardrobe. "
                                  "Try adding more items or a different occasion.",
    }


def after_check(state: StylistState) -> str:
    return "stop" if state["needs_clarification"] else "generate"


def after_validate(state: StylistState) -> str:
    if not state["feedback"]:
        return "explain"
    return "generate" if state["attempts"] < 2 else "fail"


def build_graph():
    g = StateGraph(StylistState)
    g.add_node("load_preferences", load_preferences)
    g.add_node("search_wardrobe", search_wardrobe_node)
    g.add_node("check_sufficiency", check_sufficiency)
    g.add_node("generate", generate)
    g.add_node("validate", validate)
    g.add_node("explain", explain)
    g.add_node("fail", fail)

    g.add_edge(START, "load_preferences")
    g.add_edge("load_preferences", "search_wardrobe")
    g.add_edge("search_wardrobe", "check_sufficiency")
    g.add_conditional_edges("check_sufficiency", after_check,
                            {"stop": END, "generate": "generate"})
    g.add_edge("generate", "validate")
    g.add_conditional_edges("validate", after_validate,
                            {"explain": "explain", "generate": "generate", "fail": "fail"})
    g.add_edge("explain", END)
    g.add_edge("fail", END)
    return g.compile()


_graph = build_graph()


def run_stylist(user_id: int, occasion: str, preferences: dict) -> StylistResponse:
    state = _graph.invoke({
        "user_id": user_id, "occasion": occasion, "preferences": preferences,
        "wardrobe_items": [], "outfit": None, "attempts": 0, "feedback": [],
        "needs_clarification": False, "clarification_question": None, "error": None,
    })
    if state["needs_clarification"] or state["outfit"] is None:
        return StylistResponse(outfits=[], needs_clarification=True,
                               clarification_question=state["clarification_question"])
    o = state["outfit"]
    return StylistResponse(outfits=[Outfit(
        items=[OutfitItem(**i) for i in o["items"]], explanation=o["explanation"])])
