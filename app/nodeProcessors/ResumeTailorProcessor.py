import logging
from langchain_core.messages import HumanMessage, SystemMessage
from app.state import AgentState
from app.utils.prompt_utils import read_prompt
from app.utils.llm_factory import create_llm

logger = logging.getLogger(__name__)


def create_resume_tailor_processor():
    llm = create_llm(role="default", max_tokens=4096)

    def process(state: AgentState) -> dict:
        system_prompt = read_prompt("ResumeTailor.md")
        user_message = f"""## Job Description
{state['jd_text']}

## Existing Resume
{state['raw_resume_text']}
"""
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message),
        ])

        transformed_md = response.content.strip()
        logger.info(f"ResumeTailorProcessor: got {len(transformed_md)} chars from LLM")

        return {
            "transformed_resume_md": transformed_md,
            "session_phase": "export",
        }

    return process
