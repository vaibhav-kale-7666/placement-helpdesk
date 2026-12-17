"""Gemini embeddings (no model download needed)."""
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

EMBED_MODEL = "gemini-embedding-001"


def embed(texts, task_type):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    vectors = []
    for i in range(0, len(texts), 50):
        result = client.models.embed_content(
            model=EMBED_MODEL,
            contents=texts[i:i + 50],
            config=types.EmbedContentConfig(task_type=task_type),
        )
        vectors.extend(e.values for e in result.embeddings)
    return vectors