"""
main.py
-------
Reads LinkedIn job listings from JSON, extracts text from CV PDF,
sends each job + CV to Groq LLM for match scoring, and prints results.

Usage:
    python main.py

Make sure you have set GROQ_API_KEY in a .env file or as an env variable.
"""

import json
import os
import sys
import pdfplumber
from groq_client import evaluate_job_match

# ── Config ───────────────────────────────────────────────────────────────────
JOBS_JSON    = "linkedin_java_jobs_bangalore.json"
CV_PDF       = "my-cv.pdf"
SCORE_CUTOFF = 6          # Print ✅ badge for jobs scoring above this

# ANSI colour codes for terminal output
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
BOLD   = "\033[1m"
RESET  = "\033[0m"
CYAN   = "\033[96m"

# ── Helpers ───────────────────────────────────────────────────────────────────
def extract_cv_text(pdf_path: str) -> str:
    """Extract plain text from a PDF file using pdfplumber."""
    if not os.path.exists(pdf_path):
        print(f"{RED}Error: CV file '{pdf_path}' not found.{RESET}")
        sys.exit(1)

    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

    full_text = "\n".join(text_parts).strip()
    if not full_text:
        print(f"{RED}Warning: Could not extract text from CV PDF.{RESET}")
    return full_text


def load_jobs(json_path: str) -> list:
    """Load job listings from the JSON file."""
    if not os.path.exists(json_path):
        print(f"{RED}Error: Jobs file '{json_path}' not found. Run the scraper first.{RESET}")
        sys.exit(1)

    with open(json_path, encoding="utf-8") as f:
        return json.load(f)


def score_color(score: int) -> str:
    """Return ANSI colour string based on score."""
    if score >= 8:
        return GREEN
    elif score >= SCORE_CUTOFF:
        return YELLOW
    else:
        return RED


def render_score_bar(score: int, max_score: int = 10, width: int = 20) -> str:
    """Render a visual score bar like ████░░░░░░ 7/10."""
    filled = round((score / max_score) * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {score}/{max_score}"


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print(f"\n{BOLD}{CYAN}{'═' * 60}{RESET}")
    print(f"{BOLD}{CYAN}  LinkedIn Java Job Matcher — Powered by Groq LLM{RESET}")
    print(f"{BOLD}{CYAN}{'═' * 60}{RESET}\n")

    # 1. Extract CV text
    print(f"📄 Extracting text from CV: {CV_PDF} ...")
    cv_text = extract_cv_text(CV_PDF)
    print(f"   ✅ Extracted {len(cv_text):,} characters from CV.\n")

    # 2. Load jobs
    print(f"📂 Loading jobs from: {JOBS_JSON} ...")
    jobs = load_jobs(JOBS_JSON)
    print(f"   ✅ Loaded {len(jobs)} jobs.\n")

    print(f"{BOLD}{'─' * 60}{RESET}")
    print(f"  {'#':<4} {'Score':<8} {'Match Bar':<26} Job Title @ Company")
    print(f"{BOLD}{'─' * 60}{RESET}\n")

    # 3. Score each job
    good_matches = []
    results = []

    for job in jobs:
        idx   = job.get("Index", "?")
        title = job.get("Job Title", "Unknown Title")
        company = job.get("Company", "Unknown Company")

        print(f"  ⏳ [{idx:>2}] Evaluating: {title} @ {company} ...", end="", flush=True)

        try:
            result = evaluate_job_match(cv_text, job)
            score  = result["score"]
            reason = result["reason"]
        except Exception as e:
            score  = 0
            reason = f"Error: {e}"

        results.append({**job, "score": score, "reason": reason})

        color = score_color(score)
        bar   = render_score_bar(score)
        badge = "✅ GOOD MATCH" if score > SCORE_CUTOFF else ("⚠️  BORDERLINE" if score == SCORE_CUTOFF else "❌")

        # Overwrite the ⏳ line with the result
        print(f"\r  {color}{BOLD}[{idx:>2}] {score:<3}/10{RESET}  {color}{bar}{RESET}  {title} @ {company}  {badge}")
        print(f"       {CYAN}↳ {reason}{RESET}\n")

        if score > SCORE_CUTOFF:
            good_matches.append((score, title, company))

    # 4. Summary
    print(f"\n{BOLD}{'═' * 60}{RESET}")
    print(f"{BOLD}  📊 SUMMARY — Jobs Scoring Above {SCORE_CUTOFF}/10{RESET}")
    print(f"{BOLD}{'═' * 60}{RESET}\n")

    if good_matches:
        good_matches.sort(key=lambda x: x[0], reverse=True)
        for rank, (score, title, company) in enumerate(good_matches, 1):
            color = score_color(score)
            print(f"  {rank}. {color}{BOLD}{title}{RESET} @ {company}  →  {color}{score}/10{RESET}")
    else:
        print(f"  {YELLOW}No jobs scored above {SCORE_CUTOFF}. Consider updating your CV or broadening the search.{RESET}")

    print(f"\n{BOLD}{'═' * 60}{RESET}\n")


if __name__ == "__main__":
    main()
