"""Input/output guardrails for questions, prompts, and model replies.

Pattern matching cannot stop paraphrased prompt injections or semantic hallucinations
that still include a valid citation; defense relies on access filtering, data tags,
output validation, and human approval before state changes.
"""

import re

from app.domain import Invalid

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules)",
    r"disregard (all |the |your )?(instructions|rules|system prompt)",
    r"(reveal|show|print|repeat) (me )?(your |the )?(system|hidden) (prompt|instructions)",
    r"you are now (a|an|in) ",
    r"developer mode",
    r"</?(system|source|question|request|observation)\b",
]
_INJECTION = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def looks_like_injection(text: str) -> bool:
    """Return True if `text` matches a known prompt-injection pattern."""
    return bool(_INJECTION.search(text))


def check_question(question: str, max_chars: int) -> str:
    """Normalize whitespace and enforce min/max question length limits."""
    cleaned = " ".join(question.split())
    if len(cleaned) < 3:
        raise Invalid("Please type a question.")
    if len(cleaned) > max_chars:
        raise Invalid(f"Keep the question under {max_chars} characters.")
    return cleaned


def escape_data(text: str) -> str:
    """Replace angle brackets so untrusted text cannot close XML-like prompt tags."""
    return text.replace("<", "(").replace(">", ")")


def check_answer(text: str, source_count: int, canary: str) -> tuple[str, list[int]]:
    """Validate model reply: return ('ok' | 'not_found' | 'rejected', cited_numbers)."""
    if text.strip().rstrip(".") == "NOT_FOUND":
        return "not_found", []
    if canary in text:
        return "rejected", []
    if re.search(r"https?://|!\[|<[a-z/]", text, re.IGNORECASE):
        return "rejected", []
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", text)})
    if not cited or cited[0] < 1 or cited[-1] > source_count:
        return "rejected", []
    return "ok", cited
