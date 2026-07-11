"""Generate a tailored CV and cover letter for a selected job."""
from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from prompts import prompts_template as prom
from .config import get_llm, get_logger

logger = get_logger(__name__)


def tailor_current_cv(cv_text: str, job_description: dict) -> str:
    """Rewrite the candidate's CV to target the given job."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", prom.tailor_cv_prompt_system),
        ("human", prom.tailor_cv_prompt_human),
    ])
    chain = prompt | get_llm() | StrOutputParser()
    return chain.invoke({"cv_text": cv_text, "job_description": job_description})


def generate_cover_letter(cv_text: str, job_description: dict) -> str:
    """Write a cover letter tailored to the given job."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", prom.cover_letter_prompt_system),
        ("human", prom.cover_letter_prompt_human),
    ])
    chain = prompt | get_llm() | StrOutputParser()
    return chain.invoke({"cv_text": cv_text, "job_description": job_description})
