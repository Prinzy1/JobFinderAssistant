"""Thin orchestration layer wiring the Streamlit UI to core services.

This isn't an agentic tool-calling loop (there's no LLM-driven tool
selection) -- it's a straightforward dispatcher, renamed from `agents.py`
to reflect that honestly. Kept as a single `run_agents` entry point for
compatibility with the existing stage-based UI flow; new code should
prefer calling `core/*` functions directly.
"""
from __future__ import annotations

from core import cv_parser, documents, jobs, skills
from core.config import get_logger

logger = get_logger(__name__)


def run_agents(**kwargs):
    if "extract_cv_text" in kwargs:
        return cv_parser.extract_cv_text(kwargs["extract_cv_text"], kwargs["cv_extension"])

    if "is_requirements_meet" in kwargs:
        return cv_parser.is_requirements_met(kwargs["cv_text"], kwargs["city"], kwargs["country"])

    if "extract_skills_from_csv_text" in kwargs:
        return skills.extract_skills_from_cv_text(kwargs["cv_text"])

    if "search_jobs" in kwargs:
        raw_jobs = jobs.get_jobs_adzuna(
            skills=kwargs["skills"], city=kwargs["city"], country=kwargs["country"]
        )
        return jobs.extract_most_relevant_jobs(
            skills=kwargs["skills"],
            city=kwargs["city"],
            country=kwargs["country"],
            jobs=raw_jobs,
            n_relevant_jobs=5,
        )

    if "tailor_cv_cover_letter" in kwargs:
        cv_text = kwargs["current_cv_text"]
        job = kwargs["selected_job"]
        return {
            "tailored_cv": documents.tailor_current_cv(cv_text, job),
            "cover_letter": documents.generate_cover_letter(cv_text, job),
        }

    raise ValueError(f"Unrecognized run_agents call: {list(kwargs)}")
