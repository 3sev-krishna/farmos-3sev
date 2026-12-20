"""
FarmOS V1.3 - Soil Report Ingestion

3SEV Ventures (OPC) Pvt. Ltd.

Purpose:
1. Read text-based soil laboratory PDFs.
2. Extract recognizable soil measurements.
3. Preserve reported units.
4. Validate extracted data.
5. Produce JSON for human review.

Does not modify property records.
Does not verify laboratory authenticity.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

from app.soil_intelligence import create_soil_report
from app.soil_validator import validate_soil_report_v13


BASE_DIR = Path(__file__).resolve().parent.parent

INCOMING_DIR = BASE_DIR / "local_data" / "incoming"
REVIEW_DIR = BASE_DIR / "local_data" / "review"

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PAGES = 20


# Initial text-based laboratory report patterns.
# These recognize one parameter per line.

LABELS = {
    "ph": r"(?:soil\s+)?pH",
    "ec": r"(?:electrical\s+conductivity|EC)",
    "organic_carbon": r"(?:organic\s+carbon|organic\s+C|OC)",
    "nitrogen": r"(?:available\s+)?nitrogen|available\s+N",
    "phosphorus": r"(?:available\s+)?phosphorus|available\s+P(?:2O5)?",
    "potassium": r"(?:available\s+)?potassium|available\s+K(?:2O)?",
    "sulphur": r"(?:available\s+)?sulphur|sulfur",
    "zinc": r"zinc",
    "iron": r"iron",
    "copper": r"copper",
    "manganese": r"manganese",
    "boron": r"boron",
}

UNITS = r"(?:dS/m|mg/kg|kg/ha|%)"


def get_pdf_reader():
    """Use an existing compatible PDF library."""

    try:
        from pypdf import PdfReader
        return PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader
            return PdfReader
        except ImportError as exc:
            raise RuntimeError(
                "PDF reader missing. Install pypdf in the "
                "current project using: uv add pypdf"
            ) from exc


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract readable text from a local PDF."""

    pdf_path = pdf_path.resolve()
    incoming = INCOMING_DIR.resolve()

    if pdf_path.parent != incoming:
        raise ValueError(
            "PDF must be directly inside local_data/incoming."
        )

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are accepted.")

    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)

    if pdf_path.stat().st_size > MAX_PDF_BYTES:
        raise ValueError("PDF exceeds the 10 MB limit.")

    PdfReader = get_pdf_reader()

    reader = PdfReader(str(pdf_path))

    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are not supported.")

    if not 1 <= len(reader.pages) <= MAX_PAGES:
        raise ValueError(
            "PDF must contain between 1 and 20 pages."
        )

    text_parts = []

    for page in reader.pages:
        text_parts.append(page.extract_text() or "")

    text = "\n".join(text_parts)

    if not text.strip():
        raise ValueError(
            "No readable text found. "
            "The PDF may require OCR."
        )

    return text


def extract_metadata(text: str) -> dict:
    """Extract report metadata when recognizable."""

    patterns = {
        "laboratory_name": (
            r"^\s*(?:Laboratory|Lab Name)\s*:\s*(.+)$"
        ),
        "report_date": (
            r"^\s*(?:Report Date|Test Date)\s*:\s*"
            r"(\d{4}-\d{2}-\d{2})\s*$"
        ),
        "report_reference": (
            r"^\s*(?:Report ID|Report No|Report Reference)"
            r"\s*:\s*(.+)$"
        ),
    }

    result = {
        "laboratory_name": "",
        "report_date": "",
        "report_reference": "",
    }

    for key, pattern in patterns.items():
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE | re.MULTILINE,
        )

        if match:
            result[key] = match.group(1).strip()

    return result


def extract_measurements(text: str) -> tuple:
    """
    Extract numbered soil-test table rows.

    Designed initially for the synthetic Soil Health
    Card format used in FarmOS V1.3 testing.

    Does not extract fertilizer recommendations.
    """

    extracted = {}
    warnings = []

    # Remove markdown-style formatting artifacts.
    cleaned = re.sub(r"\*+", " ", text)

    # Isolate the soil test results section.
    start = re.search(
        r"SOIL\s+TEST\s+RESULTS",
        cleaned,
        flags=re.IGNORECASE,
    )

    if not start:
        return {}, ["Soil test results section not found."]

    section = cleaned[start.end():]

    end = re.search(
        r"SOIL\s+AMENDMENT",
        section,
        flags=re.IGNORECASE,
    )

    if end:
        section = section[:end.start()]

    # Normalize irregular PDF whitespace.
    section = re.sub(r"\s+", " ", section)

    table_rows = {
        "ph": (1, r"pH"),
        "ec": (2, r"Electrical\s+Conductivity"),
        "organic_carbon": (3, r"Organic\s+Carbon"),
        "nitrogen": (4, r"Nitrogen"),
        "phosphorus": (5, r"Phosphorus"),
        "potassium": (6, r"Potassium"),
        "sulphur": (7, r"Sulphur"),
        "zinc": (8, r"Zinc"),
        "boron": (9, r"Boron"),
        "iron": (10, r"Iron"),
        "manganese": (11, r"Manganese"),
        "copper": (12, r"Copper"),
    }

    for parameter, (row_number, label) in table_rows.items():

        pattern = (
            rf"(?<!\S){row_number}\s+"
            rf"(?:Available\s+)?{label}"
            rf"\s*(?:\([^)]*\)\s*)?"
            rf"([+-]?\d+(?:\.\d+)?)"
            rf"\s*(dS/m|kg/ha|ppm\s*\(mg/kg\)|"
            rf"mg/kg|ppm|%)?"
        )

        matches = list(
            re.finditer(
                pattern,
                section,
                flags=re.IGNORECASE,
            )
        )

        if len(matches) != 1:
            warnings.append(
                f"{parameter}: Expected one matching row; "
                f"found {len(matches)}."
            )
            continue

        match = matches[0]

        value = float(match.group(1))
        original_unit = match.group(2)

        extracted[parameter] = {
            "value": value,
            "unit": (
                None if parameter == "ph"
                else original_unit
            ),
            "source": "pdf_extraction_unreviewed",
            "verified": False,
            "original_text": match.group(0),
            "original_unit": original_unit,
        }

        if original_unit is None and parameter != "ph":
            warnings.append(
                f"{parameter}: Unit not extracted."
            )

        if parameter in ("phosphorus", "potassium"):
            warnings.append(
                f"{parameter}: Verify the reported chemical "
                "form before interpreting the value."
            )

    if not extracted:
        warnings.append(
            "No measurements extracted. "
            "Manual review is required."
        )

    return extracted, warnings
  

def ingest_soil_pdf(
    pdf_filename: str,
    property_id: str,
) -> dict:
    """
    Ingest a local PDF and create a review JSON.

    Does not approve measurements or write them
    into the property database.
    """

    if not re.fullmatch(
        r"[A-Za-z0-9_-]{1,64}",
        property_id,
    ):
        raise ValueError("Invalid property ID.")

    if Path(pdf_filename).name != pdf_filename:
        raise ValueError("Provide a PDF filename only.")

    pdf_path = INCOMING_DIR / pdf_filename

    text = extract_pdf_text(pdf_path)

    metadata = extract_metadata(text)

    report = create_soil_report(
        property_id,
        metadata["laboratory_name"],
        metadata["report_date"],
        metadata["report_reference"],
    )

    extracted, warnings = extract_measurements(text)

    for parameter, measurement in extracted.items():
        report["measurements"][parameter].update(
            measurement
        )

    validation = validate_soil_report_v13(report)

    pdf_hash = hashlib.sha256(
        pdf_path.read_bytes()
    ).hexdigest()

    review_document = {
        "property_id": property_id,
        "source_file": pdf_filename,
        "source_sha256": pdf_hash,
        "document_classification": "synthetic_test_report",
        "ingestion_status": "human_review_required",
        "report": report,
        "validation": validation,
        "extraction_warnings": warnings,
        "review_decision": None,
    }

    REVIEW_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
        REVIEW_DIR
        / f"{property_id}_{pdf_hash[:12]}_review_v2.json"
    )

    # Avoid accidentally overwriting an earlier
    # review, including any human annotations.
    with output_file.open(
        "x",
        encoding="utf-8",
    ) as file:
        json.dump(
            review_document,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return {
        "status": "review_created",
        "property_id": property_id,
        "parameters_extracted": len(extracted),
        "validation_status": validation["status"],
        "review_file": str(output_file),
    }


if __name__ == "__main__":

    if len(sys.argv) != 3:
        print(
            "Usage: python -m app.soil_ingestion "
            "FILE.pdf PROPERTY_ID"
        )
        raise SystemExit(1)

    try:
        result = ingest_soil_pdf(
            sys.argv[1],
            sys.argv[2],
        )

        print(json.dumps(result, indent=2))

    except Exception as exc:
        print(f"Ingestion failed: {exc}")
        raise SystemExit(1)