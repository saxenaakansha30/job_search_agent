import logging
import os
import re
from pathlib import Path
import pdfplumber
from tavily import TavilyClient
from langchain_core.messages import HumanMessage
from app.state import AgentState

logger = logging.getLogger(__name__)

URL_PATTERN = re.compile(r"https?://[^\s]+")
MIN_JD_CHARS = 200


def _extract_url(messages) -> str | None:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            match = URL_PATTERN.search(message.content)
            if match:
                return match.group(0).rstrip(".,)\"' ")
    return None


def _fetch_jd_from_url(url: str) -> str | None:
    client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    try:
        response = client.extract(urls=[url])
        results = response.get("results", [])
        if results:
            text = results[0].get("raw_content", "").strip()
            if len(text) >= MIN_JD_CHARS:
                logger.info(f"ResumeFetchProcessor: extracted {len(text)} chars from {url}")
                return text
        logger.warning(f"ResumeFetchProcessor: URL extraction returned too little content from {url}")
    except Exception as e:
        logger.warning(f"ResumeFetchProcessor: URL extraction failed for {url} — {e}")
    return None


def _load_jd_from_file() -> str:
    jd_path = Path("data/jd.txt")
    if not jd_path.exists():
        raise FileNotFoundError(
            "No URL found in message and data/jd.txt does not exist. "
            "Provide a job URL in your message or paste the JD into data/jd.txt."
        )
    text = jd_path.read_text(encoding="utf-8").strip()
    if len(text) < MIN_JD_CHARS:
        raise ValueError("data/jd.txt appears to contain only the placeholder — please replace it with a real JD.")
    return text


def create_resume_fetch_processor():
    def process(state: AgentState) -> dict:
        # --- Resume ---
        resume_path = Path(os.environ.get("MASTER_RESUME_PATH", "resumes/master_resume.pdf"))
        if not resume_path.exists():
            raise FileNotFoundError(f"Master resume not found at: {resume_path.resolve()}")

        text_parts = []
        with pdfplumber.open(resume_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        raw_resume_text = "\n\n".join(text_parts)
        logger.info(f"ResumeFetchProcessor: extracted {len(raw_resume_text)} chars from resume")

        # --- JD: URL from message → fallback to data/jd.txt ---
        url = _extract_url(list(state.get("messages", [])))
        if url:
            logger.info(f"ResumeFetchProcessor: found URL in message — {url}")
            jd_text = _fetch_jd_from_url(url)
            if jd_text:
                source = f"URL ({url})"
            else:
                logger.info("ResumeFetchProcessor: falling back to data/jd.txt")
                jd_text = _load_jd_from_file()
                source = "data/jd.txt (URL extraction failed)"
        else:
            logger.info("ResumeFetchProcessor: no URL in message, loading data/jd.txt")
            jd_text = _load_jd_from_file()
            source = "data/jd.txt"

        logger.info(f"ResumeFetchProcessor: JD loaded from {source} ({len(jd_text)} chars)")

        return {
            "raw_resume_text": raw_resume_text,
            "jd_text": jd_text,
            "session_phase": "tailor",
        }

    return process
