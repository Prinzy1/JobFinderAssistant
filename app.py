"""Streamlit entrypoint for the Job Finder Assistant.

Thin router: renders the sidebar chrome, then repeatedly calls whichever
stage renderer matches `st.session_state.stage`, re-invoking on stage
changes within the same script run so that a stage can hand off directly
to the next one without an intermediate `st.rerun()` -- matching the
original app.py's fall-through behavior between sequential `if` blocks.
"""
from pathlib import Path

import streamlit as st

from ui import sidebar as sb
from ui.stages import (
    render_ask_inputs,
    render_extract_skills,
    render_generate_documents,
    render_search_matching_jobs,
)

ICON_PATH = Path(__file__).parent / "assets" / "jobfinder_logo_page.png"

st.set_page_config(
    page_title="Job Finder Assistant",
    page_icon=str(ICON_PATH) if ICON_PATH.exists() else "💼",
    layout="centered",
)

sb.inject_sidebar_css()
sb.render_sidebar()

if "stage" not in st.session_state:
    st.chat_message("assistant").write(
        "👋 Hi! I'm your Job Finder Assistant.\n\n"
        "Please upload your **CV**, and tell me your preferred **city** and "
        "**country** for the job search."
    )
    st.session_state.stage = "ask_inputs"

STAGE_RENDERERS = {
    "ask_inputs": render_ask_inputs,
    "extract_skills": render_extract_skills,
    "search_matching_jobs": render_search_matching_jobs,
    "generate_documents": render_generate_documents,
}

_previous_stage = None
while st.session_state.stage != _previous_stage:
    _previous_stage = st.session_state.stage
    renderer = STAGE_RENDERERS.get(st.session_state.stage)
    if renderer:
        renderer()
