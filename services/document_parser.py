"""
Document Parser Service
Handles PDF and plain text document parsing with smart chunking.
"""

import io
import re
from typing import Optional
from pypdf import PdfReader


class DocumentParser:
    """Parses and preprocesses documents for summarization."""

    MAX_CHUNK_CHARS = 12000  # ~3000 tokens per chunk

    @staticmethod
    def parse_pdf(file_bytes: bytes) -> str:
        """Extract text from a PDF file."""
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages)

    @staticmethod
    def clean_text(text: str) -> str:
        """Normalize and clean extracted text."""
        # Collapse excessive whitespace
        text = re.sub(r"[ \t]+", " ", text)
        # Collapse more than 2 consecutive newlines
        text = re.sub(r"\n{3,}", "\n\n", text)
        # Strip leading/trailing whitespace
        text = text.strip()
        return text

    @classmethod
    def chunk_text(cls, text: str, max_chars: Optional[int] = None) -> list[str]:
        """
        Split long text into manageable chunks, breaking at paragraph
        boundaries when possible.
        """
        max_chars = max_chars or cls.MAX_CHUNK_CHARS
        if len(text) <= max_chars:
            return [text]

        chunks = []
        paragraphs = text.split("\n\n")
        current_chunk = ""

        for para in paragraphs:
            # If adding this paragraph would exceed the limit, save the chunk
            if current_chunk and len(current_chunk) + len(para) + 2 > max_chars:
                chunks.append(current_chunk.strip())
                current_chunk = ""

            # If a single paragraph is longer than max, split it by sentences
            if len(para) > max_chars:
                sentences = re.split(r"(?<=[.!?])\s+", para)
                for sentence in sentences:
                    if len(current_chunk) + len(sentence) + 1 > max_chars:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                        current_chunk = sentence
                    else:
                        current_chunk += " " + sentence if current_chunk else sentence
            else:
                current_chunk += "\n\n" + para if current_chunk else para

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks

    @classmethod
    def parse(cls, text: Optional[str] = None, file_bytes: Optional[bytes] = None,
              filename: Optional[str] = None) -> str:
        """
        Main entry point: parse either raw text or a PDF file.
        Returns cleaned, ready-to-summarize text.
        """
        if file_bytes and filename and filename.lower().endswith(".pdf"):
            raw = cls.parse_pdf(file_bytes)
        elif text:
            raw = text
        else:
            raise ValueError("No document content provided.")

        return cls.clean_text(raw)
