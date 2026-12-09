"""Gemini client configured from environment, following the reference pattern."""

import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


def create_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=60_000),
    )


def model_name() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
