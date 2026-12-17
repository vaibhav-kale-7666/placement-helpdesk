"""Reads documents from data/docs, splits into chunks, stores them in ChromaDB."""
import glob

from pypdf import PdfReader

import db
from embed import embed

MAX_CHUNK = 800   # characters
OVERLAP = 100


def read_file(path):
    if path.endswith(".pdf"):
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    with open(path, encoding="utf-8") as f:
        return f.read()


def chunk(text):
    """One chunk per paragraph; long paragraphs are split with overlap."""
    chunks = []
    for para in (p.strip() for p in text.split("\n\n")):
        if not para:
            continue
        start = 0
        while True:
            chunks.append(para[start:start + MAX_CHUNK])
            if start + MAX_CHUNK >= len(para):
                break
            start += MAX_CHUNK - OVERLAP
    return chunks


def main():
    docs, ids = [], []
    for path in sorted(glob.glob("data/docs/*")):
        if path.endswith((".pdf", ".txt")):
            for i, c in enumerate(chunk(read_file(path))):
                docs.append(c)
                ids.append(f"{path}-{i}")
    if not docs:
        raise SystemExit("No .pdf or .txt files found in data/docs")
    client = db.get_client()
    try:
        client.delete_collection("placement")
    except Exception:
        pass
    client.create_collection("placement").add(
        documents=docs, embeddings=embed(docs, "RETRIEVAL_DOCUMENT"), ids=ids
    )
    print(f"Stored {len(docs)} chunks.")


if __name__ == "__main__":
    main()