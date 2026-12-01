from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class StylistState(TypedDict):
    occasion: str
    wardrobe: list[dict]
    recommendation: dict


def fake_stylist(state: StylistState):
    """Pretend the AI selected an outfit."""
    selected_item = state["wardrobe"][0]

    return {
        "recommendation": {
            "occasion": state["occasion"],
            "items": [selected_item["id"]],
            "explanation": "This item matches the requested occasion."
        }
    }


def build_test_graph():
    graph_builder = StateGraph(StylistState)

    graph_builder.add_node("stylist", fake_stylist)
    graph_builder.add_edge(START, "stylist")
    graph_builder.add_edge("stylist", END)

    return graph_builder.compile()


def test_fake_stylist_graph():
    graph = build_test_graph()

    fake_input = {
        "occasion": "casual",
        "wardrobe": [
            {
                "id": "shirt-001",
                "category": "shirt",
                "color": "blue",
            }
        ],
        "recommendation": {},
    }

    result = graph.invoke(fake_input)

    assert result["recommendation"]["occasion"] == "casual"
    assert result["recommendation"]["items"] == ["shirt-001"]
    assert "explanation" in result["recommendation"]