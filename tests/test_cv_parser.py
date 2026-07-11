import pytest

from core.cv_parser import UnsupportedFileTypeError, extract_cv_text, is_requirements_met


class TestIsRequirementsMet:
    def test_all_present_returns_true(self):
        assert is_requirements_met("some cv text", "London", "United Kingdom") is True

    @pytest.mark.parametrize(
        "cv_text,city,country",
        [
            ("", "London", "United Kingdom"),
            ("cv text", "", "United Kingdom"),
            ("cv text", "London", ""),
            (None, "London", "United Kingdom"),
            ("   ", "London", "United Kingdom"),
        ],
    )
    def test_missing_or_blank_field_returns_false(self, cv_text, city, country):
        assert is_requirements_met(cv_text, city, country) is False


class TestExtractCvText:
    def test_unsupported_extension_raises(self):
        with pytest.raises(UnsupportedFileTypeError):
            extract_cv_text(uploaded_file=None, extension="txt")

    def test_error_message_names_the_bad_extension(self):
        with pytest.raises(UnsupportedFileTypeError, match="jpg"):
            extract_cv_text(uploaded_file=None, extension="jpg")
