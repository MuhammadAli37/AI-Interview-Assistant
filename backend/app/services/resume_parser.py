from pathlib import Path
import re

class ResumeExtractionError(Exception):
    pass

def clean_text(text: str) -> str:
    paragraphs = []
    for paragraph in re.split(r"\n\s*\n", text.replace("\r", "\n")):
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in paragraph.splitlines()]
        value = "\n".join(line for line in lines if line)
        if value:
            paragraphs.append(value)
    return "\n\n".join(paragraphs).strip()

def extract_text(path: Path, file_type: str) -> str:
    try:
        if file_type == "pdf":
            from pypdf import PdfReader
            text = "\n\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
        else:
            from docx import Document
            text = "\n\n".join(paragraph.text for paragraph in Document(str(path)).paragraphs)
    except Exception as exc:
        raise ResumeExtractionError("The uploaded document could not be read. Please upload a valid PDF or DOCX file.") from exc
    text = clean_text(text)
    if not text:
        raise ResumeExtractionError("No readable text was found in this resume.")
    return text
