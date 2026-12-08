"""Local, explainable resume-to-job-description analysis dashboard."""

import streamlit as st

from analysis_engine import MAX_ANALYSIS_CHARACTERS, calculate_scores, compare_texts, summarize_categories
from resume_parser import MAX_UPLOAD_BYTES, extract_resume_text
from skill_matcher import analyze_skill_matches


st.set_page_config(
    page_title="Local Resume Analyzer",
    page_icon="🧭",
    layout="wide",
)

with st.sidebar:
    st.header("Score settings")
    skill_share = st.slider(
        "Skill coverage share",
        min_value=0,
        max_value=100,
        value=75,
        step=5,
        help="The remaining share comes from local word and character TF-IDF similarity.",
    )
    st.caption(
        f"Hybrid score = {skill_share}% weighted skill coverage + "
        f"{100 - skill_share}% text overlap. Skill importance is estimated from job-description wording."
    )

st.title("Resume Analyzer — Advanced NLP Project")
st.write(
    "An explainable, local analysis of skill evidence and text overlap between a resume and a job description."
)
st.info(
    "Educational self-review only. Scores summarize text patterns; they do not measure ability, "
    "predict interviews, or make hiring decisions."
)

resume_column, job_column = st.columns([1, 1.25])
with resume_column:
    uploaded_file = st.file_uploader(
        "Resume (PDF or DOCX)",
        type=["pdf", "docx"],
        help="Choose one file up to 10 MB. The file is read in memory by this local app.",
    )
    st.caption("Text-based PDFs and DOCX are supported. Scanned PDF images need OCR, which is not included.")

with job_column:
    job_description = st.text_area(
        "Job description",
        height=250,
        placeholder="Paste the full job description here…",
        help="The text is processed in this app session and is not sent to a model or external API.",
    )

resume_text = ""
parse_error = None
if uploaded_file is not None:
    if uploaded_file.size > MAX_UPLOAD_BYTES:
        parse_error = "This file is larger than 10 MB. Please choose a smaller file."
    else:
        try:
            resume_text = extract_resume_text(uploaded_file.name, uploaded_file.getvalue())
        except ValueError as error:
            parse_error = str(error)

if parse_error:
    st.error(parse_error)
elif uploaded_file is not None and resume_text.strip():
    with st.expander("Inspect extracted resume text"):
        st.text_area(
            "Extracted text",
            value=resume_text,
            height=300,
            disabled=True,
            label_visibility="collapsed",
        )
elif uploaded_file is not None:
    st.warning(
        "No selectable text was found. Scanned PDFs are images; use a text-based PDF or DOCX, "
        "or add an OCR step as a future project extension."
    )

st.divider()
st.subheader("Analysis dashboard")

if uploaded_file is None:
    st.write("Upload a resume and paste a job description to begin.")
elif parse_error:
    st.write("Resolve the file issue above to continue.")
elif not resume_text.strip():
    st.write("The resume does not contain readable text to analyze.")
elif not job_description.strip():
    st.write("Paste a job description to generate the comparison.")
else:
    skill_rows = analyze_skill_matches(resume_text, job_description)
    text_scores = compare_texts(resume_text, job_description)
    scores = calculate_scores(skill_rows, text_scores["combined"], skill_share)

    if text_scores["truncated"]:
        st.warning(
            f"Text similarity uses the first {MAX_ANALYSIS_CHARACTERS:,} characters of each document "
            "to keep analysis responsive. Skill matching still checks the full extracted text."
        )

    if skill_rows:
        metric_columns = st.columns(4)
        metric_columns[0].metric("Hybrid reference score", f"{scores['overall']:.0f}%")
        metric_columns[1].metric("Weighted skill coverage", f"{scores['skill_coverage']:.0f}%")
        metric_columns[2].metric("Word and phrase overlap", f"{text_scores['word'] * 100:.0f}%")
        metric_columns[3].metric("Character overlap", f"{text_scores['character'] * 100:.0f}%")

        st.caption(
            f"Skill weights: required {scores['priority_weights']['Required']:.0f}×, "
            f"standard {scores['priority_weights']['Standard']:.0f}×, "
            f"preferred {scores['priority_weights']['Preferred']:.0f}×. "
            "The slider controls the balance between skill coverage and text overlap."
        )

        category_rows = summarize_categories(skill_rows)
        with st.expander("Coverage by skill category", expanded=False):
            st.dataframe(category_rows, hide_index=True, use_container_width=True)

        st.markdown("#### Skill evidence")
        display_rows = [
            {
                "Skill": row["skill"],
                "Category": row["category"],
                "Importance": row["priority"],
                "Weight": row["weight"],
                "Status": row["status"],
                "Job-description context": row["job_context"],
                "Resume evidence": row["resume_evidence"] or "No matching skill term found.",
            }
            for row in skill_rows
        ]
        st.dataframe(display_rows, hide_index=True, use_container_width=True)
    else:
        st.warning(
            "No skills from the built-in taxonomy were found in the job description. "
            "The app will show text-overlap diagnostics only; it will not create a hybrid score."
        )
        metric_columns = st.columns(3)
        metric_columns[0].metric("Word and phrase overlap", f"{text_scores['word'] * 100:.0f}%")
        metric_columns[1].metric("Character overlap", f"{text_scores['character'] * 100:.0f}%")
        metric_columns[2].metric("Combined text overlap", f"{text_scores['combined'] * 100:.0f}%")

    with st.expander("Scoring method and interpretation"):
        st.markdown(
            f"""
            **Weighted skill coverage** divides the weights of recognized job skills found in the resume
            by the weights of all recognized job skills. Requirement cues in the same line or sentence
            assign weights: required = 3, standard = 2, preferred = 1.

            **Text overlap** combines word and two-word-phrase TF-IDF cosine similarity (75%) with
            character n-gram TF-IDF cosine similarity (25%). Character features can tolerate small
            spelling or formatting variations. These are lexical similarity measures, not contextual
            understanding or proof of competence.

            **Hybrid reference score** = {skill_share}% weighted skill coverage +
            {100 - skill_share}% combined text overlap. If no recognized job skills are detected,
            the hybrid score is omitted.
            """
        )

st.caption(
    "Privacy: resume and job-description text stay in the local app session; the app does not save them "
    "or send them to an external service. Remove the upload to clear it from the session."
)
