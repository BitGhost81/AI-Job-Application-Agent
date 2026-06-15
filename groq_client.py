"""
groq_client.py
--------------
Handles all Groq API interactions.
"""

import os
from groq import Groq

# Load API key from env variable GROQ_API_KEY or .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

SYSTEM_PROMPT = """You are an expert technical recruiter and career advisor.

Your task is to evaluate how well a candidate's CV matches a given job description.

Respond ONLY with a JSON object in this exact format (no extra text, no markdown):
{
  "score": <integer from 0 to 10>,
  "reason": "<one concise sentence explaining the score>"
}

Scoring guide:
- 0-3: Poor match — missing critical skills or wildly different domain
- 4-5: Weak match — some overlap but significant gaps
- 6:   Borderline — decent overlap but notable missing requirements
- 7-8: Good match — candidate meets most requirements
- 9-10: Excellent match — candidate strongly meets or exceeds requirements
"""


def evaluate_job_match(cv_text: str, job: dict) -> dict:
    """
    Send the CV and job details to Groq and return the parsed score + reason.
    
    Args:
        cv_text: Extracted text from the candidate's CV
        job: Dict with keys: Index, Job Title, Company, Location, Link, Job Description

    Returns:
        dict with keys: score (int), reason (str)
    """
    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is not set. "
            "Add it to a .env file (GROQ_API_KEY=gsk_...) or set it as an environment variable."
        )

    client = Groq(api_key=GROQ_API_KEY)

    user_message = f"""## Job Details

**Title:** {job.get('Job Title', 'N/A')}
**Company:** {job.get('Company', 'N/A')}
**Location:** {job.get('Location', 'N/A')}

**Job Description:**
{job.get('Job Description', 'N/A')}

---

## Candidate CV

{cv_text}

---

Please evaluate the match and respond with the JSON format specified."""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.2,
        max_tokens=256,
    )

    raw = response.choices[0].message.content.strip()

    # Parse JSON response
    import json
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        # Try to extract JSON from the response if there's surrounding text
        import re
        match = re.search(r'\{.*?\}', raw, re.DOTALL)
        if match:
            result = json.loads(match.group())
        else:
            result = {"score": 0, "reason": f"Could not parse response: {raw[:100]}"}

    return {
        "score": int(result.get("score", 0)),
        "reason": result.get("reason", "No reason provided"),
    }
