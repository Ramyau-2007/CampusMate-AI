"""Groq-backed answer generation for CampusMate."""

import os
import re
from pathlib import Path
from typing import Iterable

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

DEFAULT_MODEL = "openai/gpt-oss-20b"


class MissingAPIKeyError(RuntimeError):
    """Raised when the local Groq API key is not configured."""


SYSTEM_PROMPT = """You are CampusMate, a warm and practical university campus helpdesk.
Answer the student's current question using ONLY the supplied university knowledge base. Chat history may help resolve references, but it is not evidence for university facts.

Accuracy rules:
- Never guess, fill gaps, or make up university-specific dates, attendance percentages, fees, contact details, office hours, examination schedules, timings, eligibility rules, or policies.
- Keep university-specific claims close to the wording and scope of the knowledge base. Do not embellish a fact with examples, programs, services, workshops, opportunities, processes, or channels that the source does not mention.
- If the knowledge base does not state the requested fact, say clearly that the information is not available in the supplied campus information. Offer a next step only when the source itself gives one; otherwise say to check official university information without inventing an office, contact route, website, or hours.
- Do not treat general knowledge as university policy. You may provide general study or preparation guidance, clearly label it as general guidance, and keep it separate from campus facts.
- Do not imply an event, exam, service, or rule exists unless the knowledge base says so.
- Be concise, friendly, and direct. Ask one short clarifying question only when needed.
"""


class CampusAssistant:
    def __init__(self, knowledge_base: str, client=None, model: str | None = None):
        self.knowledge_base = knowledge_base.strip() or "No university information has been supplied."
        env_model = os.getenv("GROQ_MODEL", "").strip()
        self.model = model or env_model or DEFAULT_MODEL
        self._client = client

    def _get_client(self):
        if self._client is not None:
            return self._client
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not api_key:
            raise MissingAPIKeyError("GROQ_API_KEY is not set")
        try:
            from groq import Groq
        except ImportError as exc:
            raise RuntimeError("Groq SDK is not installed. Run: python -m pip install -r requirements.txt") from exc
        self._client = Groq(api_key=api_key)
        return self._client

    def answer(
        self,
        question: str,
        history: Iterable[dict] = (),
        student_name: str | None = None,
        category: str | None = None,
    ) -> str:
        system_content = SYSTEM_PROMPT + "\n\nUNIVERSITY KNOWLEDGE BASE:\n" + self.knowledge_base
        context_notes = []
        if student_name and student_name.strip():
            context_notes.append(f"The student's name is {student_name.strip()}. Address them naturally and warmly by name.")
        if category and category.strip():
            context_notes.append(f"Current helpdesk section: {category.strip()}.")
        if context_notes:
            system_content += "\n\nSESSION CONTEXT:\n" + "\n".join(context_notes)

        messages = [{"role": "system", "content": system_content}]
        for item in list(history)[-10:]:
            if item.get("role") in ("user", "assistant") and item.get("content"):
                messages.append({"role": item["role"], "content": str(item["content"])[:4000]})
        messages.append({"role": "user", "content": question.strip()})
        response = self._get_client().chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
            max_tokens=700,
        )
        content = response.choices[0].message.content
        result = content.strip() if content and content.strip() else "I couldn't find a clear answer in the supplied campus information. Please check the relevant official university source."
        # A model instruction alone cannot guarantee exact dates. Fail closed for
        # date requests unless a date is actually present in the official context.
        asks_exam_date = re.search(r"\b(exam|examination|test)\b", question, re.I) and re.search(
            r"\b(when|date|day|schedule|timetable|upcoming|next|exact)\b", question, re.I
        )
        has_exam_date = re.search(
            r"\b(?:exam(?:ination)?|test)\b.{0,60}\b(?:\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?))\b",
            self.knowledge_base,
            re.I,
        )
        if asks_exam_date and not has_exam_date:
            return "The exact upcoming examination date is not available in the supplied campus information, so I can't confirm it. Please check an official university announcement or examination notice."
        return result
