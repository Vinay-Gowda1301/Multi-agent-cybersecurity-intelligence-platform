"""PDF upload and incremental indexing for the local Chroma collection."""
import re
import json
from pathlib import Path
import chromadb
import pymupdf
from openai import OpenAI
from capstone2.settings import ROOT, OPENAI_API_KEY, UPLOAD_DIR

CHROMA_DIR = ROOT / "data" / "chroma"
COLLECTION = "cybersecurity_policy"
EMBED_MODEL = "text-embedding-3-small"

def _chunks(text, size=3000, overlap=350):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    out, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(". ", start + size // 2, end)
            if boundary > start:
                end = boundary + 1
        piece = text[start:end].strip()
        if piece:
            out.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return out

def index_pdf(uploaded_file):
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is missing. Add it to .env.")
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", Path(uploaded_file.name).name)
    target = UPLOAD_DIR / safe_name
    target.write_bytes(uploaded_file.getvalue())
    pdf = pymupdf.open(target)
    records = []
    for page_no, page in enumerate(pdf, start=1):
        text = page.get_text("text")
        for idx, chunk in enumerate(_chunks(text)):
            records.append({"text": chunk, "page": page_no, "chunk": idx})
    pdf.close()
    if not records:
        raise ValueError("No extractable text was found. Scanned PDFs need OCR before indexing.")
    client = OpenAI(api_key=OPENAI_API_KEY)
    chroma = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = chroma.get_or_create_collection(name=COLLECTION)
    added = 0
    indexed_chunks = []
    for offset in range(0, len(records), 64):
        batch = records[offset:offset + 64]
        embeddings = client.embeddings.create(model=EMBED_MODEL, input=[x["text"] for x in batch]).data
        ids = [f"upload_{safe_name}_{x['page']}_{x['chunk']}" for x in batch]
        for chunk_id, record in zip(ids, batch):
            indexed_chunks.append({"chunk_id": chunk_id, "source": safe_name, "source_id": "user_upload", "document": safe_name, "page": record["page"], "section": "User uploaded document", "chunk_index": record["chunk"], "text": record["text"]})
        # Upsert makes re-uploading a file idempotent.
        collection.upsert(ids=ids, documents=[x["text"] for x in batch],
            embeddings=[x.embedding for x in embeddings],
            metadatas=[{"source": safe_name, "source_id": "user_upload", "document": safe_name,
                        "page": x["page"], "section": "User uploaded document", "chunk_index": x["chunk"]} for x in batch])
        added += len(batch)
    # Keep the BM25 corpus in sync with Chroma so uploaded documents participate in hybrid retrieval.
    chunks_file = ROOT / "data" / "processed" / "chunks.json"
    chunks_file.parent.mkdir(parents=True, exist_ok=True)
    existing_chunks = json.loads(chunks_file.read_text(encoding="utf-8")) if chunks_file.exists() else []
    existing_chunks = [x for x in existing_chunks if x.get("document") != safe_name]
    existing_chunks.extend(indexed_chunks)
    chunks_file.write_text(json.dumps(existing_chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    check_pdf = pymupdf.open(target)
    page_count = len(check_pdf)
    check_pdf.close()
    return {"filename": safe_name, "pages": page_count, "chunks_indexed": added}

def list_uploaded_documents():
    return sorted(p.name for p in UPLOAD_DIR.glob("*.pdf"))
