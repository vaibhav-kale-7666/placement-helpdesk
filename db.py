"""ChromaDB helper."""
import chromadb
from chromadb.config import Settings


def get_client():
    return chromadb.PersistentClient(path="chroma_db", settings=Settings(anonymized_telemetry=False))
