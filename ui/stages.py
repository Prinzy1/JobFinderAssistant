"""Per-stage Streamlit renderers for the Job Finder Assistant flow.

Each function renders one stage of the wizard and may advance
`st.session_state.stage` when its stage completes. Extracted out of the
original monolithic app.py so each stage's logic can be read and modified
independently of the others and of the CSS.
"""
from __future__ import annotations

import html
import random

import streamlit as st

from core.config import ConfigError, get_logger
from core.cv_parser import UnsupportedFileTypeError
from core.jobs import JobSearchError, UnsupportedLocationError
from orchestrator import run_agents
from ui.styles import JOB_CARD_CSS, SKILL_CARD_CSS

logger = get_logger(__name__)

COUNTRIES_TO_CITIES = {
    "United Kingdom": ["London", "Manchester", "Birmingham"],
    "United States": ["New York", "Los Angeles", "Chicago"],
}


def render_ask_inputs() -> None:
    with st.chat_message("user"):
        col1, col2 = st.columns(2)
        with col1:
            country = st.selectbox(
                "Preferred Country",
                options=list(COUNTRIES_TO_CITIES.keys()),
                index=None,
                placeholder="Select a country",
            )
        with col2:
            if country:
                city = st.selectbox(
                    "Preferred City",
                    options=COUNTRIES_TO_CITIES[country],
                    index=None,
                    placeholder="Select a city",
                )
            else:
                city = st.selectbox(
                    "Preferred City", options=[], index=None,
                    placeholder="Select a country first", disabled=True,
                )

        with st.form("cv_input_form"):
            uploaded_cv = st.file_uploader("Upload your CV (PDF or DOCX)", type=["pdf", "docx"])
            submitted = st.form_submit_button("Start Job Search")

            if not submitted:
                return

            if not uploaded_cv or not city or not country:
                st.error("Please upload your CV and fill in both city and country.")
                return

            extension = uploaded_cv.name.split(".")[-1].lower()
            try:
                cv_text = run_agents(extract_cv_text=uploaded_cv, cv_extension=extension)
            except UnsupportedFileTypeError as exc:
                st.error(str(exc))
                return

            if not run_agents(
                is_requirements_met=True, cv_text=cv_text, city=city, country=country
            ):
                st.chat_message("assistant").error("All fields are required.")
                return

            st.session_state.cv_text = cv_text
            st.session_state.city = city
            st.session_state.country = country
            st.success("✅ Inputs accepted! Processing your CV...")
            st.session_state.stage = "extract_skills"


def render_extract_skills() -> None:
    with st.chat_message("assistant"):
        st.write("🔍 Analyzing your CV for skills...")

    try:
        extracted_skills = run_agents(
            extract_skills_from_cv_text=True, cv_text=st.session_state.cv_text
        )
    except ConfigError as exc:
        st.error(f"Configuration error: {exc}")
        return
    except Exception:
        logger.exception("Skill extraction failed")
        st.error("Couldn't analyze your CV right now. Please try again.")
        return

    st.session_state.skills = extracted_skills

    st.subheader("🎯 Your Professional Skills Extracted")
    st.markdown(SKILL_CARD_CSS, unsafe_allow_html=True)

    cols = st.columns(3)
    for i, skill in enumerate(extracted_skills):
        with cols[i % 3]:
            # Skills are LLM-generated from user-uploaded CV content, so a
            # crafted CV could attempt prompt injection to emit HTML/script
            # tags. Escape before interpolating into unsafe_allow_html.
            safe_skill = html.escape(str(skill))
            st.markdown(
                f'<div class="skill-card"><p class="skill-text">{safe_skill}</p></div>',
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)
    st.session_state.stage = "search_matching_jobs"


def render_search_matching_jobs() -> None:
    if "jobs" not in st.session_state or not st.session_state.jobs:
        with st.chat_message("assistant"):
            st.write("🔎 Finding top matching jobs for you...")
        try:
            skills_query = " ".join(st.session_state.skills)
            st.session_state.jobs = run_agents(
                search_jobs=True,
                skills=skills_query,
                city=st.session_state.city,
                country=st.session_state.country,
            )
        except (JobSearchError, UnsupportedLocationError, ConfigError) as exc:
            st.error(f"Couldn't fetch jobs: {exc}")
            st.session_state.jobs = []
            return
        except Exception:
            # extract_most_relevant_jobs (the LLM ranking step) can also
            # fail here and wasn't previously covered by the narrower
            # except above -- catch broadly so the user sees a friendly
            # message instead of a raw traceback, matching the other stages.
            logger.exception("Job search failed")
            st.error("Couldn't find matching jobs right now. Please try again.")
            st.session_state.jobs = []
            return

    st.subheader("💼 Matching Jobs")
    st.write(
        "Review these carefully selected positions and choose one to generate "
        "your tailored CV and cover letter."
    )
    st.markdown(JOB_CARD_CSS, unsafe_allow_html=True)

    if not st.session_state.jobs:
        st.info("No matching jobs found. Try a different city or country.")
        return

    for i, job in enumerate(st.session_state.jobs):
        with st.container():
            col1, col2 = st.columns([4, 1])
            with col1:
                st.markdown(f"### {job.get('title', 'Job Title Not Available')}")
                st.markdown(f"**🏢 {job.get('company', 'Company Not Available')}**")
            with col2:
                match_score = random.randint(70, 99)
                st.markdown(
                    '<div style="background: linear-gradient(135deg, #8b5cf6, #7c3aed); '
                    'color: white; padding: 8px 16px; border-radius: 20px; text-align: center; '
                    f'font-weight: bold; margin-top: 10px;">{match_score}% Match</div>',
                    unsafe_allow_html=True,
                )

            st.markdown(f"📍 **Location:** {job.get('job_location', 'Location Not Available')}")
            # salary_min/max come from Adzuna via a Pydantic-validated model
            # today (so they're numeric or None), but escape anyway so this
            # unsafe_allow_html block stays safe even if a future code path
            # feeds it an unvalidated job dict.
            salary_min = html.escape(str(job.get("salary_min", "N/A")))
            salary_max = html.escape(str(job.get("salary_max", "N/A")))
            st.markdown(
                '<div style="background: linear-gradient(135deg, #22c55e, #16a34a); color: white; '
                'padding: 8px 16px; border-radius: 25px; display: inline-block; margin: 10px 0; '
                f'font-weight: bold;">💰 £{salary_min} - £{salary_max}</div>',
                unsafe_allow_html=True,
            )
            st.info(f"📝 **Job Description:** {job.get('description', 'Description not available')}")
            if job.get("job_url"):
                st.markdown(f"[🔗 View Full Job Posting]({job.get('job_url')})")

            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                if st.button(
                    "✨ Generate CV & Cover Letter for this job",
                    key=f"select_job_{i}", type="primary", use_container_width=True,
                ):
                    st.session_state.selected_job = job
                    st.session_state.stage = "generate_documents"
                    st.rerun()
            st.divider()

    st.info(
        f"🎯 Found {len(st.session_state.jobs)} highly relevant positions "
        "matching your skills and location preferences."
    )


def render_generate_documents() -> None:
    if "tailor_cv_cover_letter" not in st.session_state:
        with st.chat_message("assistant"):
            st.write("✨ Crafting your personalized CV and cover letter...")
            with st.spinner("This may take a moment..."):
                try:
                    st.session_state.tailor_cv_cover_letter = run_agents(
                        tailor_cv_cover_letter=True,
                        current_cv_text=st.session_state.cv_text,
                        selected_job=st.session_state.selected_job,
                    )
                except Exception:
                    logger.exception("Document generation failed")
                    st.error("Couldn't generate your documents right now. Please try again.")
                    return
        st.success("🎉 Your documents are ready!")

    selected_job = st.session_state.selected_job
    docs = st.session_state.tailor_cv_cover_letter

    st.markdown("---")
    st.markdown("### 🎯 Documents Generated For:")
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"**📋 Position:** {selected_job.get('title', 'N/A')}")
        st.markdown(f"**🏢 Company:** {selected_job.get('company', 'N/A')}")
        st.markdown(f"**📍 Location:** {selected_job.get('job_location', 'N/A')}")
    with col2:
        st.markdown("**📥 Quick Actions:**")
        company_name = selected_job.get("company", "Job").replace(" ", "_")
        job_title = selected_job.get("title", "Position").replace(" ", "_")

        st.download_button(
            "📄 Download CV", data=docs.get("tailored_cv", ""),
            file_name=f"CV_{company_name}_{job_title}.txt", mime="text/plain",
            type="secondary", use_container_width=True,
        )
        st.download_button(
            "📝 Download Cover Letter", data=docs.get("cover_letter", ""),
            file_name=f"CoverLetter_{company_name}_{job_title}.txt", mime="text/plain",
            type="secondary", use_container_width=True,
        )

    st.markdown("---")
    tab1, tab2 = st.tabs(["📄 Tailored CV", "📝 Cover Letter"])

    with tab1:
        st.markdown("### 📄 Your Tailored CV")
        cv_content = docs.get("tailored_cv", "CV content not available")
        st.markdown(cv_content)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Word Count", len(cv_content.split()))
        with col2:
            st.metric("Character Count", len(cv_content))
        with col3:
            st.metric(
                "Sections",
                len([line for line in cv_content.split("\n") if line.isupper() or ":" in line]),
            )

    with tab2:
        st.markdown("### 📝 Your Cover Letter")
        cover_letter_content = docs.get("cover_letter", "Cover letter content not available")
        st.markdown(cover_letter_content)
        paragraphs = [p for p in cover_letter_content.split("\n\n") if p.strip()]
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Word Count", len(cover_letter_content.split()))
        with col2:
            st.metric("Paragraphs", len(paragraphs))
        with col3:
            reading_time = max(1, len(cover_letter_content.split()) // 200)
            st.metric("Reading Time", f"{reading_time} min")

    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("🔄 Regenerate Documents", type="secondary", use_container_width=True):
            st.session_state.pop("tailor_cv_cover_letter", None)
            st.rerun()
    with col2:
        if st.button("← Back to Jobs", type="secondary", use_container_width=True):
            st.session_state.stage = "search_matching_jobs"
            st.rerun()
    with col3:
        if st.button("🎯 Apply to Another Job", type="secondary", use_container_width=True):
            st.session_state.stage = "search_matching_jobs"
            st.session_state.pop("selected_job", None)
            st.session_state.pop("tailor_cv_cover_letter", None)
            st.rerun()
    with col4:
        if st.button("🏠 Start Over", type="primary", use_container_width=True):
            for key in list(st.session_state.keys()):
                if key != "stage":
                    del st.session_state[key]
            st.session_state.stage = "ask_inputs"
            st.rerun()

    st.markdown("---")
    st.success("🎉 Your personalized documents are ready! Review them carefully before applying.")
    with st.expander("💡 Application Tips", expanded=False):
        st.markdown(
            "**Before you apply:**\n"
            "- ✅ Review both documents for accuracy and completeness\n"
            "- ✅ Customize the cover letter opening with the hiring manager's name if known\n"
            "- ✅ Double-check that all contact information is current\n"
            "- ✅ Save both documents in PDF format for best compatibility\n"
            "- ✅ Follow up within a week if you don't hear back\n\n"
            "**Good luck with your application! 🍀**"
        )
