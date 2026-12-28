#!/usr/bin/env python3
"""Build the targeted resume and review pack from application-profile.json.

Requires Python 3.10+ and python-docx. PDF output additionally requires Typst.
No network requests or external services.
The original resume.json and Typst templates are never modified.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_profile(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    required = {"name", "target", "summary", "contact_lines", "skills", "experience", "education", "cover_letter_paragraphs"}
    missing = required - data.keys()
    if missing:
        raise ValueError(f"Missing profile fields: {', '.join(sorted(missing))}")
    words = len(" ".join(data["cover_letter_paragraphs"]).split())
    if words != 120:
        raise ValueError(f"Cover letter must contain 120 whitespace-delimited words; found {words}.")
    for job in data["experience"]:
        ids = [b["source_bullet"] for b in job["highlights"]]
        if len(ids) != len(set(ids)):
            raise ValueError(f"Duplicate source bullet in {job['company']}")
        for b in job["highlights"]:
            if not b["text"].strip() or not isinstance(b["include"], bool):
                raise ValueError(f"Invalid bullet in {job['company']}")
    return data


def selected(job: dict) -> list[dict]:
    return [b for b in job["highlights"] if b["include"]]


def heading(data: dict) -> str:
    return f"{data['target']['title']} | {data['target']['focus']}"


def application_jobs(data: dict) -> list[dict]:
    return sorted(
        (job for job in data["experience"] if selected(job)),
        key=lambda job: job["earlier"],
    )


def resume_text(data: dict, *, markdown: bool = False) -> str:
    h1, h2, h3 = ("# ", "## ", "### ") if markdown else ("", "", "")
    lines = [h1 + data["name"], "", heading(data), ""]
    for contact in data["contact_lines"]:
        lines += [contact, ""]
    lines += [h2 + "SUMMARY", "", data["summary"], "", h2 + "SKILLS", ""]
    lines += [f"- {s['label']}: {s['text']}" if markdown else f"{s['label']}: {s['text']}" for s in data["skills"]]
    lines += ["", h2 + "EXPERIENCE", ""]
    earlier_started = False
    for job in application_jobs(data):
        if job["earlier"] and not earlier_started:
            lines += [h2 + "EARLIER EXPERIENCE", ""]
            earlier_started = True
        lines += [f"{h3}{job['company']} | {job['title']}", "", job["period"], ""]
        lines += [f"- {b['text']}" for b in selected(job)]
        lines.append("")
    edu = data["education"]
    lines += [h2 + "EDUCATION", "", f"{edu['institution']} | {edu['period']}", "", "; ".join(edu["degrees"]), ""]
    return "\n".join(lines)


def bullet_bank(data: dict) -> str:
    src = data["source"]
    total = sum(len(j["highlights"]) for j in data["experience"])
    kept = sum(len(selected(j)) for j in data["experience"])
    lines = ["# Complete outcome-led bullet bank", "", f"{total} experience bullets rewritten; {kept} selected for the application resume.", "", f"Source: `{src['repository']}/{src['path']}` at commit `{src['commit']}`. Each number below maps to the original bullet within that role.", "", "Source-reported claims are not independently audited. Unselected bullets are a review bank, not all approved for submission. No estimated results have been invented.", ""]
    for job in data["experience"]:
        lines += [f"## {job['company']} | {job['title']} | {job['period']}", ""]
        for b in job["highlights"]:
            status = "SELECTED" if b["include"] else "OMITTED FROM APPLICATION"
            lines += [f"### Original bullet {b['source_bullet']} — {status}", "", b["text"], ""]
            if b.get("review_note"):
                lines += [f"Review: {b['review_note']}", ""]
    return "\n".join(lines)


def cover_letter(data: dict) -> str:
    return "\n\n".join(data["cover_letter_paragraphs"]) + "\n"


def build_docx(data: dict, path: Path) -> None:
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.style import WD_STYLE_TYPE
    except ImportError as exc:
        raise RuntimeError("Install the document dependency: python -m pip install python-docx") from exc
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin, sec.bottom_margin = Inches(0.6), Inches(0.6)
    sec.left_margin, sec.right_margin = Inches(0.7), Inches(0.7)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.line_spacing = 1.05
    normal.paragraph_format.space_after = Pt(4)
    for key in ["Heading 1", "Heading 2"]:
        styles[key].font.name = "Arial"
        styles[key].font.size = Pt(10.5)
        styles[key].font.bold = True
        styles[key].font.color.rgb = RGBColor(0, 0, 0)
        styles[key].paragraph_format.space_before = Pt(9 if key == "Heading 1" else 6)
        styles[key].paragraph_format.space_after = Pt(3)
        styles[key].paragraph_format.keep_with_next = True
    lb = styles.add_style("Resume Bullet", WD_STYLE_TYPE.PARAGRAPH)
    lb.base_style = normal
    lb.font.name = "Arial"
    lb.font.size = Pt(10.5)
    lb.paragraph_format.left_indent = Inches(0.14)
    lb.paragraph_format.first_line_indent = Inches(-0.14)
    lb.paragraph_format.space_after = Pt(3)
    lb.paragraph_format.line_spacing = 1.05
    lb.paragraph_format.widow_control = True
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(data["name"])
    r.bold, r.font.size = True, Pt(22)
    p = doc.add_paragraph(heading(data))
    p.paragraph_format.space_after = Pt(4)
    for text in data["contact_lines"]:
        p = doc.add_paragraph(text)
        p.paragraph_format.space_after = Pt(2)
        for r in p.runs:
            r.font.size = Pt(9.5)
    doc.add_heading("SUMMARY", level=1)
    doc.add_paragraph(data["summary"])
    doc.add_heading("SKILLS", level=1)
    for skill in data["skills"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.add_run(skill["label"] + ": ").bold = True
        p.add_run(skill["text"])
    doc.add_heading("EXPERIENCE", level=1)
    earlier_started = False
    for job in application_jobs(data):
        if job["earlier"] and not earlier_started:
            doc.add_heading("EARLIER EXPERIENCE", level=1)
            earlier_started = True
        doc.add_heading(f"{job['company']} | {job['title']}", level=2)
        p = doc.add_paragraph(job["period"])
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        for r in p.runs:
            r.font.size = Pt(9.5)
        for b in selected(job):
            p = doc.add_paragraph(style="Resume Bullet")
            p.add_run("- ")
            p.paragraph_format.keep_together = True
            # Emphasize only an actual numeric prefix; no inserted claims.
            match = re.match(r"(\$?\d[\d,.]*\+?%?)(.*)", b["text"])
            if match:
                p.add_run(match.group(1)).bold = True
                p.add_run(match.group(2))
            else:
                p.add_run(b["text"])
    edu = data["education"]
    doc.add_heading("EDUCATION", level=1)
    p = doc.add_paragraph()
    p.add_run(edu["institution"]).bold = True
    p.add_run(" | " + edu["period"])
    p.paragraph_format.keep_with_next = True
    doc.add_paragraph("; ".join(edu["degrees"]))
    doc.core_properties.author = data["name"]
    doc.core_properties.title = f"{data['name']} - {heading(data)}"
    doc.core_properties.subject = "Application resume; target role is provisional"
    doc.save(path)


def build_pdf(data: dict, path: Path) -> None:
    executable = shutil.which("typst")
    if executable is None:
        raise RuntimeError("PDF export requires Typst. The DOCX and text files have still been created.")
    subprocess.run(
        [executable, "compile", "--pdf-standard", "ua-1", "--input",
         f"profile={json.dumps(data)}", str(ROOT / "resume-application.typ"), str(path)],
        check=True, timeout=90,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=ROOT / "application-profile.json")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "build" / "application")
    parser.add_argument("--pdf", action="store_true", help="Also export a tagged PDF using Typst")
    args = parser.parse_args()
    try:
        data = load_profile(args.profile)
        out = args.out_dir.resolve()
        out.mkdir(parents=True, exist_ok=True)
        (out / "ari-lerner-resume-application.md").write_text(resume_text(data, markdown=True), encoding="utf-8")
        (out / "ari-lerner-resume-application.txt").write_text(resume_text(data), encoding="utf-8")
        (out / "cover-letter-120-words.txt").write_text(cover_letter(data), encoding="utf-8")
        (out / "complete-bullet-rewrite.md").write_text(bullet_bank(data), encoding="utf-8")
        docx = out / "ari-lerner-resume-application.docx"
        build_docx(data, docx)
        if args.pdf:
            build_pdf(data, docx.with_suffix(".pdf"))
        print(f"Created application files in {out}")
        print(f"Rewritten bullets: {sum(len(j['highlights']) for j in data['experience'])}; selected: {sum(len(selected(j)) for j in data['experience'])}; cover letter: 120 words")
        return 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
