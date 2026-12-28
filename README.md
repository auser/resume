# Ari Lerner: founder and application resumes

Two deliberately separate versions are maintained:

- **Founder / portfolio resume:** the original `resume.json`, modular Typst templates, and designed two-column layout.
- **Application resume:** `application-profile.json`, a focused single-column résumé with a two-page Typst PDF, a DOCX alternative, outcome-led bullets, and a 120-word cover letter.

The application uses the headline **Technologist | Machine Learning, AI & Cybersecurity**. It describes Ari's areas of work, not a historical job title. Confirm the actual role before tailoring `target`, `summary`, selection flags, and letter to a specific posting. `application-review.md` explains the review and remaining evidence checks.

## Founder version

`resume.typ` and `resume-ats.typ` use the unchanged original `resume.json`. Modular styling remains in `lib/theme.typ`, `lib/helpers.typ`, `lib/components.typ`, and `lib/sections.typ`.

```bash
just
just doctor
just build
just watch
just watch-open
```

## Typst cover letters

`cover-letter-template.typ` reads shared personal details from `resume.json` and job-specific content from a JSON configuration. With the default `cover-letter.json`:

```bash
typst compile cover-letter-template.typ build/cover-letter.pdf
```

To maintain multiple letters, copy the configuration for each application and select it through Typst's CLI input. The output path can be chosen independently:

```bash
typst compile --input config=letters/acme.json \
  cover-letter-template.typ build/acme-cover-letter.pdf

typst compile --input config=letters/example.json \
  cover-letter-template.typ build/example-cover-letter.pdf
```

Configuration paths are resolved within the Typst project root. If no `config` input is supplied, the template falls back to `cover-letter.json`.

## Application version

Use `ari-lerner-resume-application.docx` for application portals that accept Word documents,
or the text-based PDF when a portal requests PDF. For AI agents or direct text ingestion,
use `ari-lerner-resume-application.md` (structured headings and lists) or
`ari-lerner-resume-application.txt` (plain text). All four exports contain the same
resume content in the same order. The two-column founder PDF is for presentation,
not the preferred file for parsing.

Python 3.10+ and python-docx are required for the application pack. Typst 0.14+
builds a tagged PDF/UA-1 from `resume-application.typ`; LibreOffice is not needed.
The PDF validation command uses Poppler (`pdftotext` and `pdfinfo`). The builder
performs no network requests.

```bash
python3 -m venv .venv-application
source .venv-application/bin/activate
python -m pip install -r requirements-application.txt

# DOCX, Markdown, plain text, all 45 rewrites, and the cover letter:
just build-application

# Also export the two-page PDF using Typst:
just build-application-pdf

# Check generated structure, content, reading order, and word count:
just check-application

# Check DOCX, Markdown, and plain text without building a PDF:
python scripts/check_application.py
```

Equivalent commands without Just:

```bash
python scripts/build_application.py --pdf
python scripts/check_application.py --pdf
```

To build only the default application PDF, without Python dependencies:

```bash
mkdir -p build/application
typst compile --pdf-standard ua-1 resume-application.typ build/application/ari-lerner-resume-application.pdf
```

Output: `build/application/`. Visually inspect the PDF after changing the profile:
the validation command requires the application PDF to fit within two pages.
GitHub Actions builds and checks the application pack on pull requests and
pushes to `main`. Releases from `main` attach only
`ari-lerner-resume-application.pdf`. The founder templates remain available
for local builds and are not built or published by the release workflow.

## Application source and review

`application-profile.json` contains all **45** rewritten experience bullets. `include: true` selects the bullets used in the application résumé. `source_bullet` maps each rewrite to its original bullet within the same employer entry. Review notes are never printed in the submitted resume. `complete-bullet-rewrite.md` is generated for editorial review, not submission.

The profile records the source commit, the provisional target, and the fact that numerical claims are source-reported rather than independently audited. No fabricated metrics or estimated ranges have been introduced. Conditional, benchmark-specific, and unsupported-scope claims are excluded or qualified; see the review notes before reusing them.

The cover letter must contain exactly 120 whitespace-delimited words in its body. Salutations and signatures are not generated or counted. The builder rejects other lengths so editing a title cannot silently break the requested length.

These checks establish document structure and text preservation, **not** a universal ATS score or an employer ranking. Local builds do not publish anything or change the original founder content.
