import logging
import re
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Flowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from app.state import AgentState

logger = logging.getLogger(__name__)

# Single-column layout — ATS reads text linearly; multi-column breaks parser output.
# Helvetica is a standard PDF Type 1 font, always embedded and ATS-parseable.

ACCENT_COLOR = colors.HexColor("#1B4F8A")   # navy blue
RULE_COLOR   = colors.HexColor("#E0E0E0")   # light grey divider
TEXT_COLOR   = colors.HexColor("#1A1A1A")
MUTED_COLOR  = colors.HexColor("#555555")


class _AccentHeading(Flowable):
    """Section heading with a solid left accent bar — visually distinct, ATS-invisible."""

    def __init__(self, text: str, font_size: int = 11):
        super().__init__()
        self.text = text
        self.font_size = font_size
        self.height = font_size + 8
        self.width = 0   # set by doctemplate

    def wrap(self, available_width, available_height):
        self.width = available_width
        return available_width, self.height

    def draw(self):
        canvas = self.canv
        bar_w, bar_h = 1.5 * mm, self.height * 0.75
        bar_y = (self.height - bar_h) / 2

        canvas.setFillColor(ACCENT_COLOR)
        canvas.rect(0, bar_y, bar_w, bar_h, fill=1, stroke=0)

        canvas.setFillColor(ACCENT_COLOR)
        canvas.setFont("Helvetica-Bold", self.font_size)
        canvas.drawString(bar_w + 4 * mm, bar_y + 2, self.text.upper())


def _styles() -> dict:
    return {
        "name": ParagraphStyle(
            "name",
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            textColor=TEXT_COLOR,
            alignment=TA_CENTER,
            spaceAfter=2,
        ),
        "contact": ParagraphStyle(
            "contact",
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=MUTED_COLOR,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "summary": ParagraphStyle(
            "summary",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=TEXT_COLOR,
            spaceAfter=4,
        ),
        "h3": ParagraphStyle(
            "h3",
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            textColor=TEXT_COLOR,
            spaceBefore=6,
            spaceAfter=1,
        ),
        "normal": ParagraphStyle(
            "normal",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=TEXT_COLOR,
            spaceAfter=3,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=TEXT_COLOR,
            leftIndent=10,
            firstLineIndent=0,
            spaceAfter=3,
        ),
        "skill_label": ParagraphStyle(
            "skill_label",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=TEXT_COLOR,
            spaceAfter=3,
        ),
    }


def _parse_contact_line(line: str) -> str:
    """Join multiple contact tokens with a · separator if they look like separate items."""
    parts = [p.strip() for p in re.split(r"\s{2,}|\|", line) if p.strip()]
    return "  ·  ".join(parts) if len(parts) > 1 else line


def _build_pdf(md_text: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    s = _styles()
    story = []
    lines = md_text.splitlines()
    i = 0
    in_header = True   # first # block = name/contact header

    while i < len(lines):
        stripped = lines[i].strip()

        if not stripped:
            story.append(Spacer(1, 3))
            i += 1
            continue

        # --- Name (# heading) ---
        if stripped.startswith("# "):
            text = stripped[2:].strip()
            if in_header:
                story.append(Paragraph(text, s["name"]))
            else:
                story.append(Paragraph(text, s["h3"]))
            i += 1
            continue

        # --- Section heading (## heading) ---
        if stripped.startswith("## "):
            in_header = False
            text = stripped[3:].strip()
            story.append(Spacer(1, 6))
            story.append(_AccentHeading(text))
            story.append(Spacer(1, 4))
            i += 1
            continue

        # --- Job title / sub-heading (### heading) ---
        if stripped.startswith("### "):
            text = stripped[4:].strip()
            story.append(Paragraph(text, s["h3"]))
            i += 1
            continue

        # --- Bullet ---
        if stripped.startswith("- ") or stripped.startswith("* "):
            story.append(Paragraph(f"&bull;&nbsp; {stripped[2:]}", s["bullet"]))
            i += 1
            continue

        # --- Skill category line: "Category: skill1, skill2" ---
        if re.match(r"^[^:]{1,40}:\s+\S", stripped) and not stripped.startswith("http"):
            colon = stripped.index(":")
            label = stripped[:colon].strip()
            rest = stripped[colon + 1:].strip()
            story.append(Paragraph(f"<b>{label}:</b> {rest}", s["skill_label"]))
            i += 1
            continue

        # --- Contact / header info lines (immediately after name, before first ##) ---
        if in_header:
            story.append(Paragraph(_parse_contact_line(stripped), s["contact"]))
            i += 1
            continue

        # --- Normal paragraph ---
        story.append(Paragraph(stripped, s["normal"]))
        i += 1

    doc.build(story)


def _extract_company(md_text: str) -> str:
    match = re.search(r"^COMPANY:\s*(.+)$", md_text, re.MULTILINE)
    if match:
        raw = match.group(1).strip()
        return re.sub(r"[^\w\s-]", "", raw).strip().replace(" ", "-").lower()
    return "company"


def _extract_role(md_text: str) -> str:
    match = re.search(r"^ROLE:\s*(.+)$", md_text, re.MULTILINE)
    if match:
        return match.group(1).strip()
    return ""


def _clean_md(md_text: str) -> str:
    cleaned = re.sub(r"^COMPANY:.*$", "", md_text, flags=re.MULTILINE)
    cleaned = re.sub(r"^ROLE:.*$", "", cleaned, flags=re.MULTILINE)
    return cleaned.strip()


def _save_session_summary(company: str, role: str, resume_path: Path, jd_text: str) -> None:
    from datetime import datetime
    summary_path = Path("data/session_summary.md")
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    jd_path = Path(f"data/jd_{company}.txt")
    jd_path.write_text(jd_text, encoding="utf-8")

    content = (
        f"COMPANY: {company}\n"
        f"ROLE: {role}\n"
        f"RESUME: {resume_path}\n"
        f"JD: {jd_path}\n"
        f"GENERATED: {datetime.now().strftime('%Y-%m-%d')}\n"
        f"APPLIED: No\n"
    )
    summary_path.write_text(content, encoding="utf-8")
    logger.info(f"PDFExportProcessor: session summary saved to {summary_path}")


def create_pdf_export_processor():
    def process(state: AgentState) -> dict:
        md_text = state.get("transformed_resume_md", "")
        company = _extract_company(md_text)
        role = _extract_role(md_text)
        clean_md = _clean_md(md_text)

        output_path = Path(f"resumes/resume-{company}.pdf")
        _build_pdf(clean_md, output_path)
        _save_session_summary(company, role, output_path, state.get("jd_text", ""))

        logger.info(f"PDFExportProcessor: saved to {output_path}")
        print(f"\nResume saved: {output_path.resolve()}")
        print(f"Session summary: {Path('data/session_summary.md').resolve()}\n")

        return {
            "output_pdf_path": str(output_path),
            "session_phase": "done",
        }

    return process
