import logging
import re
import shutil
from datetime import datetime
from pathlib import Path
from app.state import AgentState

logger = logging.getLogger(__name__)

SUMMARY_PATH = Path("data/session_summary.md")
APPLICATIONS_PATH = Path("APPLICATIONS.md")
APPLICATIONS_DIR = Path("applications")

HEADER = (
    "# Job Applications\n\n"
    "| Company | Role | Generated | Applied | Resume | JD |\n"
    "|---------|------|-----------|---------|--------|----|\n"
)


def _read_summary() -> dict | None:
    if not SUMMARY_PATH.exists():
        return None
    fields = {}
    for line in SUMMARY_PATH.read_text(encoding="utf-8").splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    return fields if fields else None


def _folder_slug(company: str, role: str) -> str:
    def slugify(s: str) -> str:
        return re.sub(r"[^\w\s-]", "", s).strip().lower().replace(" ", "-")
    return f"{slugify(company)}_{slugify(role)}"


def _create_application_folder(fields: dict) -> tuple[Path, Path]:
    company = fields.get("COMPANY", "unknown")
    role    = fields.get("ROLE", "unknown")
    slug    = _folder_slug(company, role)
    folder  = APPLICATIONS_DIR / slug
    folder.mkdir(parents=True, exist_ok=True)

    # copy resume
    resume_src = Path(fields.get("RESUME", ""))
    resume_dst = folder / "resume.pdf"
    if resume_src.exists():
        shutil.copy2(resume_src, resume_dst)
    else:
        logger.warning(f"MarkAppliedProcessor: resume not found at {resume_src}")

    # copy JD
    jd_src = Path(fields.get("JD", ""))
    jd_dst = folder / "jd.txt"
    if jd_src.exists():
        shutil.copy2(jd_src, jd_dst)
    else:
        logger.warning(f"MarkAppliedProcessor: JD file not found at {jd_src}")

    return resume_dst, jd_dst


def _append_row(fields: dict, resume_dst: Path, jd_dst: Path) -> None:
    company   = fields.get("COMPANY", "Unknown")
    role      = fields.get("ROLE", "Unknown")
    generated = fields.get("GENERATED", datetime.now().strftime("%Y-%m-%d"))
    applied   = datetime.now().strftime("%Y-%m-%d")

    resume_link = f"[Resume]({resume_dst})" if resume_dst.exists() else "—"
    jd_link     = f"[JD]({jd_dst})" if jd_dst.exists() else "—"
    row = f"| {company} | {role} | {generated} | {applied} | {resume_link} | {jd_link} |\n"

    if not APPLICATIONS_PATH.exists():
        APPLICATIONS_PATH.write_text(HEADER + row, encoding="utf-8")
    else:
        content = APPLICATIONS_PATH.read_text(encoding="utf-8")
        if not content.strip().startswith("# Job Applications"):
            content = HEADER + content
        APPLICATIONS_PATH.write_text(content + row, encoding="utf-8")

    # flip APPLIED in summary
    updated = re.sub(r"^APPLIED:.*$", "APPLIED: Yes",
                     SUMMARY_PATH.read_text(encoding="utf-8"), flags=re.MULTILINE)
    SUMMARY_PATH.write_text(updated, encoding="utf-8")


def create_mark_applied_processor():
    def process(state: AgentState) -> dict:
        fields = _read_summary()

        if not fields:
            print("\nNo resume session found. Run 'tailor my resume' first.\n")
            return {"session_phase": "done"}

        if fields.get("APPLIED", "No") == "Yes":
            company = fields.get("COMPANY", "this company")
            role    = fields.get("ROLE", "this role")
            print(f"\nAlready marked as applied for {role} at {company}.\n")
            return {"session_phase": "done"}

        resume_dst, jd_dst = _create_application_folder(fields)
        _append_row(fields, resume_dst, jd_dst)

        company = fields.get("COMPANY", "")
        role    = fields.get("ROLE", "")
        logger.info(f"MarkAppliedProcessor: logged application for {role} at {company}")
        print(f"\nMarked as applied — {role} at {company}")
        print(f"Application folder: {(APPLICATIONS_DIR / _folder_slug(company, role)).resolve()}")
        print(f"Dashboard: {APPLICATIONS_PATH.resolve()}\n")

        return {"session_phase": "done"}

    return process
