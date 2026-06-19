from pathlib import Path
from langchain_core.messages import HumanMessage


def read_prompt(filename: str) -> str:
    prompts_dir = Path(__file__).parent.parent / "prompts"
    return (prompts_dir / filename).read_text()


def ensure_ends_with_human(messages: list) -> list:
    """Ensures the last message is a HumanMessage before LLM invoke."""
    if not messages or not isinstance(messages[-1], HumanMessage):
        return list(messages) + [HumanMessage(content="Please proceed.")]
    return list(messages)
