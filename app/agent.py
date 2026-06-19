import logging
from langgraph.graph import StateGraph, END, START

from app.state import AgentState
from app.nodeProcessors import (
    create_router_node,
    create_general_query_processor,
    create_resume_fetch_processor,
    create_resume_tailor_processor,
    create_pdf_export_processor,
    create_mark_applied_processor,
)

logger = logging.getLogger(__name__)


def _route_intent(state: AgentState) -> str:
    return state.get("user_intent", "general_query")


class ResumeAgent:
    def __init__(self):
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(AgentState)

        builder.add_node("router", create_router_node())
        builder.add_node("general_query", create_general_query_processor())
        builder.add_node("resume_fetch", create_resume_fetch_processor())
        builder.add_node("resume_tailor", create_resume_tailor_processor())
        builder.add_node("pdf_export", create_pdf_export_processor())
        builder.add_node("mark_applied", create_mark_applied_processor())

        builder.add_edge(START, "router")
        builder.add_conditional_edges("router", _route_intent, {
            "tailor_resume": "resume_fetch",
            "mark_applied":  "mark_applied",
            "general_query": "general_query",
        })
        builder.add_edge("general_query", END)
        builder.add_edge("mark_applied", END)
        builder.add_edge("resume_fetch", "resume_tailor")
        builder.add_edge("resume_tailor", "pdf_export")
        builder.add_edge("pdf_export", END)

        return builder.compile()

    def run(self, user_message: str) -> None:
        from langchain_core.messages import HumanMessage
        initial_state: AgentState = {
            "messages": [HumanMessage(content=user_message)],
            "user_intent": "",
            "session_phase": "route",
            "jd_text": "",
            "raw_resume_text": "",
            "transformed_resume_md": "",
            "output_pdf_path": "",
        }
        logger.info(f"ResumeAgent: starting with message='{user_message}'")
        self.graph.invoke(initial_state)
