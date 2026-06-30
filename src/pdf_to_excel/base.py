"""Base types shared by every PDF source."""

from __future__ import annotations

import json
import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExtractedData:
    """Container for the records extracted from a single PDF.

    Each source defines what `sheets` contains: keys are sheet names,
    values are lists of frozen dataclass instances from the source's models.
    """

    source_id: str
    sheets: dict[str, list[Any]] = field(default_factory=dict)


class Extractor(ABC):
    """Every PDF source implements this interface."""

    source_id: str

    @abstractmethod
    def extract(self, pdf_path: Path) -> ExtractedData:
        """Read the PDF at `pdf_path` and return the structured data."""


class ExcelWriter(ABC):
    """Every PDF source implements this interface (one writer per source)."""

    @abstractmethod
    def write(self, data: ExtractedData, output_path: Path) -> None:
        """Write `data` to an .xlsx file at `output_path`."""


def _load_env() -> None:
    """Load .env from the project root if python-dotenv is installed."""
    try:
        from dotenv import load_dotenv
        env_path = Path(__file__).resolve().parents[3] / ".env"
        if env_path.exists():
            load_dotenv(env_path)
    except ImportError:
        pass


def get_api_key() -> str | None:
    """Return the Anthropic API key from the environment, or None if not set."""
    _load_env()
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    return key if key else None


class ClaudeExtractor(Extractor):
    """Generic extractor that sends PDF pages to Claude API and parses the JSON response.

    Falls back gracefully if the API key is missing — callers should check
    `get_api_key()` before instantiating this class.
    """

    source_id = "claude_generic"

    def extract(self, pdf_path: Path) -> ExtractedData:
        import base64

        try:
            import anthropic
        except ImportError:
            raise RuntimeError(
                "The 'anthropic' package is not installed. "
                "Run: pip install anthropic"
            )

        api_key = get_api_key()
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. "
                "Add it to your .env file and re-run."
            )

        log.info("Using Claude API to extract %s", pdf_path.name)
        client = anthropic.Anthropic(api_key=api_key)

        # Convert PDF pages to images using pymupdf if available, else send text
        pages_content = self._build_page_content(pdf_path)

        prompt = (
            "You are a data extraction assistant. "
            "Extract ALL tables from this PDF page by page. "
            "Return a JSON object where each key is a sheet/table name and "
            "each value is a list of row objects (dicts with column names as keys). "
            "Use null for missing values. Return ONLY valid JSON, no explanation."
        )

        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=8096,
            messages=[
                {
                    "role": "user",
                    "content": pages_content + [{"type": "text", "text": prompt}],
                }
            ],
        )

        raw = message.content[0].text.strip()
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
            raw = raw.rsplit("```", 1)[0]

        sheets_raw: dict[str, list[dict]] = json.loads(raw)
        sheets: dict[str, list[Any]] = {k: v for k, v in sheets_raw.items()}
        return ExtractedData(source_id=self.source_id, sheets=sheets)

    def _build_page_content(self, pdf_path: Path) -> list[dict]:
        """Return a list of message content blocks — images if pymupdf available, else text."""
        import base64

        try:
            import fitz  # pymupdf

            content = []
            with fitz.open(str(pdf_path)) as doc:
                for i, page in enumerate(doc):
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    b64 = base64.standard_b64encode(img_bytes).decode()
                    content.append({"type": "text", "text": f"Page {i + 1}:"})
                    content.append(
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": b64,
                            },
                        }
                    )
            return content

        except ImportError:
            # pymupdf not installed — fall back to text extraction via pdfplumber
            log.warning("pymupdf not installed; sending text to Claude instead of images")
            import pdfplumber

            content = []
            with pdfplumber.open(pdf_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    content.append({"type": "text", "text": f"Page {i + 1}:\n{text}"})
            return content
