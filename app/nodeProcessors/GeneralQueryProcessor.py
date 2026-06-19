import logging
from langchain_core.messages import HumanMessage, SystemMessage
from app.state import AgentState
from app.utils.prompt_utils import read_prompt
from app.utils.llm_factory import create_llm

logger = logging.getLogger(__name__)


def create_general_query_processor():
    llm = create_llm(role="general")

    def process(state: AgentState) -> dict:
        messages = list(state.get("messages", []))
        system_prompt = read_prompt("GeneralQuery.md")

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            *messages,
        ])

        print(f"\n{response.content}\n")
        return {"session_phase": "done"}

    return process
