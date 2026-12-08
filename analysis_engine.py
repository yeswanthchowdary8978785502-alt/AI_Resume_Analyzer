"""Local TF-IDF similarity and transparent score combination."""

from collections import defaultdict

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from skill_matcher import PRIORITY_WEIGHTS


MAX_ANALYSIS_CHARACTERS = 100_000


def _cosine_score(resume_text: str, job_description: str, *, characters: bool) -> float:
    """Fit a two-document TF-IDF space and return the cosine similarity."""
    if characters:
        vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
            max_features=50_000,
        )
    else:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            strip_accents="unicode",
            sublinear_tf=True,
            max_features=50_000,
        )

    try:
        matrix = vectorizer.fit_transform([job_description, resume_text])
    except ValueError:
        # Very short or punctuation-only input can produce an empty word vocabulary.
        return 0.0
    return float(cosine_similarity(matrix[0:1], matrix[1:2])[0, 0])


def compare_texts(resume_text: str, job_description: str) -> dict[str, float | bool]:
    """Measure word/phrase and character-level TF-IDF overlap locally."""
    truncated = (
        len(resume_text) > MAX_ANALYSIS_CHARACTERS
        or len(job_description) > MAX_ANALYSIS_CHARACTERS
    )
    resume_sample = resume_text[:MAX_ANALYSIS_CHARACTERS]
    job_sample = job_description[:MAX_ANALYSIS_CHARACTERS]

    word_score = _cosine_score(resume_sample, job_sample, characters=False)
    character_score = _cosine_score(resume_sample, job_sample, characters=True)
    combined = 0.75 * word_score + 0.25 * character_score
    return {
        "word": word_score,
        "character": character_score,
        "combined": combined,
        "truncated": truncated,
    }


def calculate_scores(
    skill_rows: list[dict[str, object]], text_similarity: float, skill_share: int
) -> dict[str, object]:
    """Return weighted skill coverage and its configurable hybrid score."""
    total_weight = sum(float(row["weight"]) for row in skill_rows)
    matched_weight = sum(
        float(row["weight"]) for row in skill_rows if row["status"] == "Matched"
    )
    skill_coverage = matched_weight / total_weight if total_weight else 0.0
    overall = (skill_share / 100) * skill_coverage + (1 - skill_share / 100) * text_similarity

    return {
        "skill_coverage": skill_coverage * 100,
        "overall": overall * 100,
        "priority_weights": dict(PRIORITY_WEIGHTS),
    }


def summarize_categories(skill_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """Summarize weighted coverage within each detected skill category."""
    totals: dict[str, float] = defaultdict(float)
    matched: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    matched_counts: dict[str, int] = defaultdict(int)

    for row in skill_rows:
        category = str(row["category"])
        weight = float(row["weight"])
        totals[category] += weight
        counts[category] += 1
        if row["status"] == "Matched":
            matched[category] += weight
            matched_counts[category] += 1

    return [
        {
            "Category": category,
            "Weighted coverage": round(100 * matched[category] / totals[category]),
            "Matched skills": f"{matched_counts[category]} / {counts[category]}",
        }
        for category in totals
    ]
