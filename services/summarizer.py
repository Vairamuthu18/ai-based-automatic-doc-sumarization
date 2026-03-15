"""
AI Summarizer Service
Handles document summarization using Groq API (OpenAI-compatible) with structured prompts.
"""

import json
import os
from typing import Optional
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class SummarizerService:
    """AI-powered document summarizer using Groq API."""

    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY not found in environment. "
                "Create a .env file with your key."
            )
        # Groq provides an OpenAI-compatible API
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )
        self.model = "llama-3.3-70b-versatile"

    def _build_system_prompt(
        self,
        doc_type: str,
        summary_length: str,
        extract_case_law: bool = False,
        extract_research: bool = False,
        bullet_abstract: bool = False,
    ) -> str:
        """Build the system prompt based on options."""

        length_map = {
            "short": "Provide a SHORT summary of approximately 5 sentences total.",
            "medium": "Provide a MEDIUM-length summary of approximately 150-200 words.",
            "detailed": (
                "Provide a DETAILED, fully structured summary "
                "following the complete output format."
            ),
        }
        length_instruction = length_map.get(
            summary_length.lower(),
            "Provide a DETAILED, fully structured summary.",
        )

        # ── Base JSON schema fields ──────────────────────────────────
        schema_fields = [
            '  "title": "document title or inferred title"',
            '  "core_topic": "one sentence describing the main topic"',
            '  "key_points": ["point 1", "point 2", "point 3", "point 4", "point 5"]',
            '  "detailed_summary": "structured paragraph summary of the entire document"',
            '  "important_concepts": [\n'
            '    {"term": "Term 1", "explanation": "brief explanation"},\n'
            '    {"term": "Term 2", "explanation": "brief explanation"}\n'
            '  ]',
            '  "arguments_findings": [\n'
            '    {"argument": "major argument or finding", "reasoning": "supporting reasoning"}\n'
            '  ]',
            '  "conclusion": "main takeaway of the document"',
            '  "practical_implications": "why this document matters"',
        ]

        # ── Optional extraction fields ───────────────────────────────
        if extract_case_law:
            schema_fields.append(
                '  "case_law": {\n'
                '    "case_name": "name of the case",\n'
                '    "court": "court name",\n'
                '    "legal_issue": "the central legal issue",\n'
                '    "judgment": "the judgment/ruling",\n'
                '    "legal_principle": "the legal principle established"\n'
                '  }'
            )

        if extract_research:
            schema_fields.append(
                '  "research_extraction": {\n'
                '    "research_problem": "the research problem",\n'
                '    "methodology": "methodology used",\n'
                '    "results": "key results",\n'
                '    "limitations": "limitations noted"\n'
                '  }'
            )

        if bullet_abstract:
            schema_fields.append(
                '  "bullet_abstract": '
                '["bullet 1", "bullet 2", "bullet 3", "bullet 4", "bullet 5"]'
            )

        schema_body = ",\n".join(schema_fields)
        json_schema = "{\n" + schema_body + "\n}"

        # ── Assemble full system prompt ──────────────────────────────
        system = (
            "You are an advanced AI specialized in summarizing complex "
            "legal and academic documents.\n\n"
            "Your task is to analyze long, complex documents and produce "
            "structured summaries that preserve the essential meaning, "
            "arguments, and conclusions without distorting the original intent.\n\n"
            "You must prioritize:\n"
            "- accuracy\n"
            "- logical structure\n"
            "- preservation of key legal/academic terminology\n"
            "- clarity for readers who may not be experts\n\n"
            "Avoid speculation and do not invent information that does not "
            "appear in the text.\n"
            "When summarizing, identify the key arguments, findings, and implications.\n"
            "Always follow the structured output format provided.\n\n"
            f"DOCUMENT TYPE: {doc_type}\n"
            f"{length_instruction}\n\n"
            "You MUST return a valid JSON object with the following structure:\n"
            f"{json_schema}\n\n"
            "Return ONLY valid JSON. Do not include markdown code fences "
            "or any text outside the JSON object."
        )

        return system

    def summarize(
        self,
        text: str,
        doc_type: str = "Academic",
        summary_length: str = "detailed",
        title: Optional[str] = None,
        author: Optional[str] = None,
        date: Optional[str] = None,
        extract_case_law: bool = False,
        extract_research: bool = False,
        bullet_abstract: bool = False,
    ) -> dict:
        """
        Summarize a document using Groq LLM.
        Returns a structured dictionary with the summary.
        """
        system_prompt = self._build_system_prompt(
            doc_type=doc_type,
            summary_length=summary_length,
            extract_case_law=extract_case_law,
            extract_research=extract_research,
            bullet_abstract=bullet_abstract,
        )

        # Build user message with metadata
        parts = []
        if title:
            parts.append(f"Document Title: {title}")
        parts.append(f"Document Type: {doc_type}")
        if author:
            parts.append(f"Author(s): {author}")
        if date:
            parts.append(f"Publication Date: {date}")
        parts.append(f"\nText:\n{text}")
        user_msg = "\n".join(parts)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
            max_tokens=4096,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content.strip()

        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            result = {
                "detailed_summary": raw,
                "error": "Failed to parse structured output",
            }

        return result

    def summarize_chunks(self, chunks: list[str], **kwargs) -> dict:
        """
        Summarize a long document by processing chunks individually
        and then synthesizing a final summary.
        """
        if len(chunks) == 1:
            return self.summarize(chunks[0], **kwargs)

        # Phase 1: Summarize each chunk
        chunk_summaries = []
        for i, chunk in enumerate(chunks):
            partial = self.summarize(
                chunk,
                doc_type=kwargs.get("doc_type", "Academic"),
                summary_length="medium",
                title=kwargs.get("title"),
            )
            chunk_summaries.append(
                partial.get("detailed_summary", str(partial))
            )

        # Phase 2: Synthesize all chunk summaries into final output
        combined = "\n\n---\n\n".join(
            [f"[Section {i+1}]\n{s}" for i, s in enumerate(chunk_summaries)]
        )
        synthesis_prompt = (
            "The following are partial summaries of consecutive sections "
            "of a single document. Synthesize them into one coherent, "
            "structured summary.\n\n" + combined
        )

        return self.summarize(synthesis_prompt, **kwargs)
