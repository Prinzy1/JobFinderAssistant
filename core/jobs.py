"""Job search (Adzuna) and LLM-based relevance ranking."""
from __future__ import annotations

import os
import urllib.parse
from typing import List, Optional

import requests
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from prompts import prompts_template as prom
from .config import get_llm, get_logger

logger = get_logger(__name__)

ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api/jobs"
RESULTS_PER_PAGE = 100
REQUEST_TIMEOUT_SECONDS = 15

# Adzuna needs exact location strings per country, so supported locations
# are explicit rather than free-text. Extend these two dicts to add more.
COUNTRY_MAP = {
    "United Kingdom": {"url_code": "gb", "param": "uk"},
    "United States": {"url_code": "us", "param": "us"},
}
CITY_MAP = {
    "London": "London",
    "Manchester": "North West England",
    "Birmingham": "West Midlands",
    "New York": "New York",
    "Los Angeles": "California",
    "Chicago": "Illinois",
}


class UnsupportedLocationError(ValueError):
    """Raised when a country/city isn't in the supported location maps."""


class JobSearchError(RuntimeError):
    """Raised when the Adzuna API call fails."""


class JobPosting(BaseModel):
    job_id: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    company: Optional[str] = None
    salary_max: Optional[float] = None
    salary_min: Optional[float] = None
    job_created_date: Optional[str] = None
    job_category: Optional[str] = None
    job_url: Optional[str] = None
    job_location: Optional[str] = None
    location_latitude: Optional[float] = None
    location_longitude: Optional[float] = None


class RelevantJobs(BaseModel):
    jobs: List[JobPosting] = Field(
        description="The most relevant job postings, ranked best-first."
    )


def get_jobs_adzuna(skills: str, city: str, country: str) -> List[dict]:
    """Query Adzuna for jobs matching the given skills, city, and country."""
    if not skills or not city or not country:
        raise ValueError("Skills, city, and country are required.")

    if country not in COUNTRY_MAP:
        raise UnsupportedLocationError(
            f"Country '{country}' isn't supported yet. Supported: {list(COUNTRY_MAP)}"
        )
    if city not in CITY_MAP:
        raise UnsupportedLocationError(
            f"City '{city}' isn't supported yet. Supported: {list(CITY_MAP)}"
        )

    country_info = COUNTRY_MAP[country]
    app_id = urllib.parse.quote(os.getenv("ADZUNA_APP_ID", ""))
    app_key = urllib.parse.quote(os.getenv("ADZUNA_API_KEY", ""))
    url = (
        f"{ADZUNA_BASE_URL}/{country_info['url_code']}/search/1"
        f"?app_id={app_id}"
        f"&app_key={app_key}"
        f"&results_per_page={RESULTS_PER_PAGE}"
        f"&what_or={urllib.parse.quote(skills)}"
        f"&location0={urllib.parse.quote(country_info['param'])}"
        f"&location1={urllib.parse.quote(CITY_MAP[city])}"
    )

    logger.info("Querying Adzuna: country=%s city=%s", country, city)

    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise JobSearchError(f"Could not reach Adzuna: {exc}") from exc

    if response.status_code != 200:
        # Truncate the raw response body before it reaches JobSearchError --
        # this message can end up shown directly in the UI (ui/stages.py),
        # and third-party error bodies shouldn't be echoed verbatim/unbounded.
        body_preview = response.text[:200]
        raise JobSearchError(
            f"Adzuna API failed: {response.status_code} - {body_preview}"
        )

    return parse_jobs(response.json())


def parse_jobs(raw_jobs: dict) -> List[dict]:
    """Normalize Adzuna's raw response into the app's internal job shape.

    Guards every nested `.get()` with `or {}` -- the original version did
    `job.get('company', None).get('display_name', None)`, which raises
    AttributeError whenever a job entry is missing the `company` key
    entirely (a real, observed shape from the Adzuna API).
    """
    parsed_jobs = []
    for index, job in enumerate(raw_jobs.get("results", []), start=1):
        company = job.get("company") or {}
        category = job.get("category") or {}
        location = job.get("location") or {}

        parsed_jobs.append({
            "job_id": index,
            "title": job.get("title"),
            "description": job.get("description"),
            "company": company.get("display_name"),
            "salary_max": job.get("salary_max"),
            "salary_min": job.get("salary_min"),
            "job_created_date": job.get("created"),
            "job_category": category.get("label"),
            "job_url": job.get("redirect_url"),
            "job_location": location.get("display_name"),
            "location_latitude": job.get("latitude"),
            "location_longitude": job.get("longitude"),
        })
    return parsed_jobs


def extract_most_relevant_jobs(
    skills: str, city: str, country: str, jobs: List[dict], n_relevant_jobs: int = 5
) -> List[dict]:
    """Ask the LLM to rank and select the most relevant jobs.

    Uses structured output instead of `ast.literal_eval` on raw model text,
    so malformed output raises a clear validation error instead of crashing
    the app deep in a string-eval call.
    """
    if not jobs:
        return []

    prompt = ChatPromptTemplate.from_messages([
        ("system", prom.extract_most_rel_jobs_prompt_system.format(n_jobs=n_relevant_jobs)),
        ("human", prom.extract_most_rel_jobs_prompt_human),
    ])
    structured_llm = get_llm().with_structured_output(RelevantJobs)
    chain = prompt | structured_llm

    result: RelevantJobs = chain.invoke({
        "skills": skills,
        "n_jobs": n_relevant_jobs,
        "jobs": jobs,
    })

    return [job.model_dump() for job in result.jobs]
