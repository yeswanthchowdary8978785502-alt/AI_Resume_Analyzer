"""Rule-based skill detection with requirement weighting and evidence snippets."""

import re


# Add a canonical skill and its variants here to expand the project taxonomy.
# Single-letter R is case-sensitive to reduce accidental matches in normal writing.
SKILL_ALIASES = {
    "Python": ("python",),
    "SQL": ("sql", "structured query language"),
    "Java": ("java",),
    "C++": ("c++", "cpp"),
    "JavaScript": ("javascript", "ecmascript"),
    "R": ("R", "R programming", "R language"),
    "Machine learning": ("machine learning", "ml"),
    "Deep learning": ("deep learning",),
    "Natural language processing": ("natural language processing", "nlp"),
    "Computer vision": ("computer vision",),
    "Generative AI / LLMs": ("generative ai", "large language model", "llm", "transformer"),
    "Prompt engineering": ("prompt engineering",),
    "TensorFlow": ("tensorflow",),
    "PyTorch": ("pytorch", "torch"),
    "scikit-learn": ("scikit-learn", "scikit learn", "sklearn"),
    "Pandas": ("pandas",),
    "NumPy": ("numpy",),
    "Matplotlib": ("matplotlib",),
    "Seaborn": ("seaborn",),
    "Excel": ("excel", "microsoft excel"),
    "Tableau": ("tableau",),
    "Power BI": ("power bi",),
    "Git": ("git", "github", "gitlab"),
    "Linux": ("linux",),
    "Docker": ("docker",),
    "AWS": ("aws", "amazon web services"),
    "Microsoft Azure": ("azure", "microsoft azure"),
    "Google Cloud": ("google cloud", "gcp"),
    "REST APIs": ("rest api", "rest apis", "restful api", "restful apis"),
    "Statistics": ("statistics", "statistical analysis"),
    "Data analysis": ("data analysis", "data analytics"),
    "Data visualization": ("data visualization", "data visualisation"),
    "Data cleaning": ("data cleaning", "data preprocessing", "data wrangling"),
    "Feature engineering": ("feature engineering",),
    "Model evaluation": ("model evaluation", "model validation"),
    "Regression": ("regression",),
    "Classification": ("classification",),
    "Clustering": ("clustering",),
}

SKILL_CATEGORIES = {
    "Python": "Programming",
    "SQL": "Programming",
    "Java": "Programming",
    "C++": "Programming",
    "JavaScript": "Programming",
    "R": "Programming",
    "Machine learning": "Machine learning",
    "Deep learning": "Machine learning",
    "Natural language processing": "Machine learning",
    "Computer vision": "Machine learning",
    "Generative AI / LLMs": "Machine learning",
    "Prompt engineering": "Machine learning",
    "TensorFlow": "Frameworks",
    "PyTorch": "Frameworks",
    "scikit-learn": "Frameworks",
    "Pandas": "Data tools",
    "NumPy": "Data tools",
    "Matplotlib": "Data tools",
    "Seaborn": "Data tools",
    "Excel": "Data tools",
    "Tableau": "Data tools",
    "Power BI": "Data tools",
    "Git": "Engineering tools",
    "Linux": "Engineering tools",
    "Docker": "Engineering tools",
    "AWS": "Cloud and APIs",
    "Microsoft Azure": "Cloud and APIs",
    "Google Cloud": "Cloud and APIs",
    "REST APIs": "Cloud and APIs",
    "Statistics": "Analytics methods",
    "Data analysis": "Analytics methods",
    "Data visualization": "Analytics methods",
    "Data cleaning": "Analytics methods",
    "Feature engineering": "Analytics methods",
    "Model evaluation": "Analytics methods",
    "Regression": "Analytics methods",
    "Classification": "Analytics methods",
    "Clustering": "Analytics methods",
}

PRIORITY_WEIGHTS = {"Required": 3.0, "Standard": 2.0, "Preferred": 1.0}

_REQUIRED_CUE = re.compile(
    r"\b(?:required|must[-\s]+have|essential|mandatory|minimum\s+qualifications?)\b",
    re.IGNORECASE,
)
_PREFERRED_CUE = re.compile(
    r"\b(?:preferred|nice[-\s]+to[-\s]+have|bonus|desirable|a\s+plus)\b", re.IGNORECASE
)


def _compile_alias(alias: str) -> re.Pattern[str]:
    """Build a whole-term pattern, allowing flexible spaces in phrases."""
    phrase = r"\s+".join(re.escape(part) for part in alias.split())
    flags = 0 if alias == "R" else re.IGNORECASE
    return re.compile(rf"(?<![A-Za-z0-9]){phrase}(?![A-Za-z0-9])", flags)


_COMPILED_ALIASES = {
    skill: tuple((alias, _compile_alias(alias)) for alias in aliases)
    for skill, aliases in SKILL_ALIASES.items()
}


def _segments(text: str) -> list[str]:
    """Split text into usable lines/sentences for local requirement cues."""
    pieces = []
    for line in text.splitlines() or [text]:
        pieces.extend(re.split(r"(?<=[.!?;])\s+", line))
    return [piece.strip(" \t•*-\u2022") for piece in pieces if piece.strip(" \t•*-\u2022")]


def _find_alias(text: str, skill: str):
    for alias, pattern in _COMPILED_ALIASES[skill]:
        match = pattern.search(text)
        if match:
            return alias, match
    return None, None


def _short_context(text: str, match: re.Match[str], limit: int = 180) -> str:
    """Return a compact line of evidence around a found skill term."""
    start = text.rfind("\n", 0, match.start()) + 1
    end = text.find("\n", match.end())
    if end < 0:
        end = len(text)

    if end - start > limit:
        start = max(start, match.start() - limit // 2)
        end = min(end, match.end() + limit // 2)
    snippet = " ".join(text[start:end].split())
    if start > 0:
        snippet = "…" + snippet
    if end < len(text):
        snippet += "…"
    return snippet


def _priority_for(context: str) -> str:
    if _REQUIRED_CUE.search(context):
        return "Required"
    if _PREFERRED_CUE.search(context):
        return "Preferred"
    return "Standard"


def find_skills(text: str) -> list[str]:
    """Return recognized canonical skills in the taxonomy's display order."""
    return [
        skill
        for skill, aliases in _COMPILED_ALIASES.items()
        if any(pattern.search(text) for _, pattern in aliases)
    ]


def analyze_skill_matches(resume_text: str, job_description: str) -> list[dict[str, object]]:
    """Compare recognized job skills with resume text and retain evidence."""
    job_segments = _segments(job_description)
    rows = []

    for skill in SKILL_ALIASES:
        mentions = []
        for segment in job_segments:
            _, found = _find_alias(segment, skill)
            if found:
                mentions.append((segment, found, _priority_for(segment)))
        if not mentions:
            continue

        # When a skill is mentioned more than once, honor its strongest requirement cue.
        job_context, job_match, priority = max(
            mentions, key=lambda mention: PRIORITY_WEIGHTS[mention[2]]
        )
        _, resume_match = _find_alias(resume_text, skill)
        rows.append(
            {
                "skill": skill,
                "category": SKILL_CATEGORIES.get(skill, "Other"),
                "priority": priority,
                "weight": PRIORITY_WEIGHTS[priority],
                "status": "Matched" if resume_match else "Missing",
                "job_context": _short_context(job_context, job_match),
                "resume_evidence": _short_context(resume_text, resume_match) if resume_match else "",
            }
        )

    return rows
