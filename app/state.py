from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
import operator


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    user_intent: str
    session_phase: str
    jd_text: str
    raw_resume_text: str
    transformed_resume_md: str
    output_pdf_path: str
