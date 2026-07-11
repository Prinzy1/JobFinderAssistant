"""Skill extraction from CV text using the shared LLM."""
from __future__ import annotations

from typing import List

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from prompts import prompts_template as prom
from .config import get_llm, get_logger

logger = get_logger(__name__)


class ExtractedSkills(BaseModel):
    skills: List[str] = Field(
        description="Top 5 core, reusable skills extracted from the CV, lowercase."
    )


def extract_skills_from_cv_text(cv_text: str) -> List[str]:
    """Extract the top skills from CV text as a structured list.

    Returns a list of skill strings instead of a raw, space-joined string
    so multi-word skills (e.g. "project management") survive intact --
    the original implementation split on whitespace, which silently broke
    any skill with more than one word.
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", prom.extract_skills_from_cv_text_prompt_system),
        ("human", prom.extract_skills_from_cv_text_prompt_human),
    ])
    structured_llm = get_llm().with_structured_output(ExtractedSkills)
    chain = prompt | structured_llm

    try:
        result: ExtractedSkills = chain.invoke({"cv_text": cv_text})
    except Exception:
        logger.exception("Skill extraction failed")
        raise

    return result.skills
