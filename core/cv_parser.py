"""CV ingestion: extracting raw text from uploaded PDF/DOCX files."""
from __future__ import annotations

from typing import BinaryIO

from docx import Document

from .config import get_logger

logger = get_logger(__name__)

SUPPORTED_EXTENSIONS = ("pdf", "docx")


class UnsupportedFileTypeError(ValueError):
    """Raised when a CV file isn't a supported format."""


def extract_cv_text_from_pdf(file: BinaryIO) -> str:
    """Extract plain text from an uploaded PDF file object."""
    import fitz  # PyMuPDF

    text = ""
    with fitz.open(stream=file.read(), filetype="pdf") as doc:
        for page in doc:
            text += page.get_text()
    return text


def extract_cv_text_from_docx(file: BinaryIO) -> str:
    """Extract plain text from an uploaded DOCX file object."""
    doc = Document(file)
    return "\n".join(paragraph.text for paragraph in doc.paragraphs)


def extract_cv_text(uploaded_file: BinaryIO, extension: str) -> str:
    """Dispatch to the right extractor based on file extension.

    Raises UnsupportedFileTypeError for anything other than pdf/docx instead
    of silently returning an empty string (the original behavior let the
    flow continue with a blank CV).
    """
    extension = extension.lower().lstrip(".")
    if extension == "pdf":
        return extract_cv_text_from_pdf(uploaded_file)
    if extension == "docx":
        return extract_cv_text_from_docx(uploaded_file)
    raise UnsupportedFileTypeError(
        f"Unsupported file type '.{extension}'. Please upload a PDF or DOCX file."
    )


def is_requirements_met(cv_text: str, city: str, country: str) -> bool:
    """Check that all three required inputs are present and non-empty."""
    return all(
        isinstance(value, str) and value.strip()
        for value in (cv_text, city, country)
    )
