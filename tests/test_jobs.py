import pytest

from core.jobs import UnsupportedLocationError, get_jobs_adzuna, parse_jobs


class TestParseJobs:
    def test_empty_results(self):
        assert parse_jobs({"count": 0, "results": []}) == []

    def test_maps_fields_correctly(self):
        raw = {
            "count": 1,
            "results": [{
                "title": "Data Engineer",
                "description": "Build pipelines",
                "company": {"display_name": "Acme"},
                "salary_max": 80000,
                "salary_min": 60000,
                "created": "2026-01-01",
                "category": {"label": "IT Jobs"},
                "redirect_url": "https://example.com/job/1",
                "location": {"display_name": "London, UK"},
                "latitude": 51.5,
                "longitude": -0.1,
            }],
        }
        [job] = parse_jobs(raw)
        assert job["job_id"] == 1
        assert job["title"] == "Data Engineer"
        assert job["company"] == "Acme"
        assert job["job_location"] == "London, UK"

    def test_missing_nested_dict_does_not_crash(self):
        # `company` (and category/location) can be entirely absent from a
        # real Adzuna result. The original code did
        # `job.get('company', None).get('display_name', None)`, which
        # raises AttributeError as soon as `company` is missing.
        raw = {"count": 1, "results": [{"title": "Untitled Role"}]}
        [job] = parse_jobs(raw)
        assert job["title"] == "Untitled Role"
        assert job["company"] is None
        assert job["job_category"] is None
        assert job["job_location"] is None

    def test_job_ids_increment_from_one(self):
        raw = {"count": 2, "results": [{"title": "A"}, {"title": "B"}]}
        jobs = parse_jobs(raw)
        assert [job["job_id"] for job in jobs] == [1, 2]


class TestGetJobsAdzuna:
    def test_unsupported_country_raises(self):
        with pytest.raises(UnsupportedLocationError):
            get_jobs_adzuna(skills="python", city="London", country="Nowhereland")

    def test_unsupported_city_raises(self):
        with pytest.raises(UnsupportedLocationError):
            get_jobs_adzuna(skills="python", city="Nowhere City", country="United Kingdom")

    @pytest.mark.parametrize(
        "skills,city,country",
        [
            ("", "London", "United Kingdom"),
            ("python", "", "United Kingdom"),
            ("python", "London", ""),
        ],
    )
    def test_missing_args_raises_value_error(self, skills, city, country):
        with pytest.raises(ValueError):
            get_jobs_adzuna(skills=skills, city=city, country=country)
