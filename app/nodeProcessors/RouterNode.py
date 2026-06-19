import logging
from langchain_core.messages import HumanMessage, SystemMessage
from app.state import AgentState
from app.utils.prompt_utils import read_prompt
from app.utils.llm_factory import create_llm

logger = logging.getLogger(__name__)

VALID_INTENTS = {"tailor_resume", "mark_applied", "general_query"}


def create_router_node():
    llm = create_llm(role="router")

    def route(state: AgentState) -> dict:
        messages = list(state.get("messages", []))
        system_prompt = read_prompt("Router.md")

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            *messages,
        ])

        intent = response.content.strip().lower().strip("`\"' ")
        if intent not in VALID_INTENTS:
            logger.warning(f"RouterNode: unrecognised intent '{intent}', falling back to general_query")
            intent = "general_query"

        logger.info(f"RouterNode: intent = {intent}")
        return {"user_intent": intent}

    return route
