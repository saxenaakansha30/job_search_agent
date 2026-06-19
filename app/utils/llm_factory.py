import os
from langchain_core.language_models import BaseChatModel


def create_llm(role: str = "default", max_tokens: int = 4096) -> BaseChatModel:
    """
    Returns a LangChain chat model based on LLM_PROVIDER env var.

    Role → env var mapping:
      router  → LLM_ROUTER_MODEL_NAME  (fallback: LLM_MODEL_NAME)
      general → LLM_GENERAL_MODEL_NAME (fallback: LLM_MODEL_NAME)
      default → LLM_MODEL_NAME

    Supported providers (set via LLM_PROVIDER):
      anthropic — requires: pip install langchain-anthropic
      gemini    — requires: pip install langchain-google-genai

    Universal env vars (work for all providers):
      LLM_API_KEY      — API key
      LLM_API_BASE_URL — custom / proxy base URL (optional)
    """
    provider = os.environ.get("LLM_PROVIDER", "anthropic").lower()

    model_env_map = {
        "router":  "LLM_ROUTER_MODEL_NAME",
        "general": "LLM_GENERAL_MODEL_NAME",
    }
    model_name = os.environ.get(
        model_env_map.get(role, "LLM_MODEL_NAME"),
        os.environ["LLM_MODEL_NAME"],
    )

    api_key  = os.environ.get("LLM_API_KEY")
    base_url = os.environ.get("LLM_API_BASE_URL")

    if provider == "anthropic":
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError:
            raise ImportError(
                "langchain-anthropic is required for LLM_PROVIDER=anthropic.\n"
                "Install it with: pip install langchain-anthropic"
            )
        return ChatAnthropic(
            model=model_name,
            max_tokens=max_tokens,
            **({"api_key": api_key} if api_key else {}),
            **({"base_url": base_url} if base_url else {}),
        )

    if provider == "gemini":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError:
            raise ImportError(
                "langchain-google-genai is required for LLM_PROVIDER=gemini.\n"
                "Install it with: pip install langchain-google-genai"
            )
        return ChatGoogleGenerativeAI(
            model=model_name,
            **({"google_api_key": api_key} if api_key else {}),
            **({"base_url": base_url} if base_url else {}),
        )

    if provider == "openai":
        try:
            from langchain_openai import ChatOpenAI
        except ImportError:
            raise ImportError(
                "langchain-openai is required for LLM_PROVIDER=openai.\n"
                "Install it with: uv sync --extra openai"
            )
        return ChatOpenAI(
            model=model_name,
            **({"api_key": api_key} if api_key else {}),
            **({"base_url": base_url} if base_url else {}),
        )

    raise ValueError(
        f"Unsupported LLM_PROVIDER='{provider}'. Supported values: anthropic, gemini"
    )
