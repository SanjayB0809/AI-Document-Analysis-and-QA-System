import sys
import time
import uuid
from pathlib import Path

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models
from langchain_groq import ChatGroq
from pypdf import PdfReader

import constants as coon
from settings import sett

embedder = TextEmbedding(model_name=coon.EMBED_MODEL)
qdrant = QdrantClient(url=sett.qdrant_url, api_key=sett.qdrant_key, timeout=120)

llm = ChatGroq(model=sett.model_name, api_key=sett.groq_api_key, temperature=0, max_retries=3, timeout=60)
backup = ChatGroq(model="llama-3.1-8b-instant", api_key=sett.groq_api_key, temperature=0, max_retries=3, timeout=60)
llm = llm.with_fallbacks([backup])

_indexed = False


def ensure_collection():
    global _indexed
    if not qdrant.collection_exists(coon.COLLECTION_NAME):
        qdrant.create_collection(
            collection_name=coon.COLLECTION_NAME,
            vectors_config=models.VectorParams(size=coon.VECTOR_SIZE, distance=models.Distance.COSINE),
        )
    if not _indexed:  # filters on "source" and "owner" need payload indexes
        for field in ("source", "owner"):
            try:
                qdrant.create_payload_index(
                    collection_name=coon.COLLECTION_NAME, field_name=field,
                    field_schema=models.PayloadSchemaType.KEYWORD)
            except Exception:
                pass
        _indexed = True


def embed(texts):
    return [v.tolist() for v in embedder.embed(texts)]


def chunk(text, max_chars: int = 800, overlap: int = 100):
    text = " ".join(text.split())
    chunks, start = [], 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            cut = text.rfind(". ", start, end)
            if cut > start + max_chars // 2:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - overlap
    return [c for c in chunks if c]


def read_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return "\n\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def _doc_filter(name, owner=None):
    must = [models.FieldCondition(key="source", match=models.MatchValue(value=name))]
    if owner:
        must.append(models.FieldCondition(key="owner", match=models.MatchValue(value=owner)))
    return models.Filter(must=must)


def ingest_file(path: Path, owner=None) -> int:
    ensure_collection()
    texts = chunk(read_file(path))
    if not texts:
        return 0
    # replace older chunks of this same file (only this owner's copy when an owner is given)
    qdrant.delete(collection_name=coon.COLLECTION_NAME,
                  points_selector=models.FilterSelector(filter=_doc_filter(path.name, owner)))
    payload = {"source": path.name}
    if owner:
        payload["owner"] = owner
    points = [models.PointStruct(id=str(uuid.uuid4()), vector=vec, payload={**payload, "text": t})
              for vec, t in zip(embed(texts), texts)]
    BATCH = 16
    for i in range(0, len(points), BATCH):
        for attempt in range(4):
            try:
                qdrant.upsert(collection_name=coon.COLLECTION_NAME, points=points[i:i + BATCH], wait=True)
                break
            except Exception as e:
                if attempt == 3:
                    raise
                print(f"  upload retry {attempt + 1} ({type(e).__name__})")
                time.sleep(2 * (attempt + 1))
    return len(points)


def delete_document(name, owner):
    """Remove one user's document vectors. Other documents (and other users' same-named files) are untouched."""
    if not owner:
        raise ValueError("owner is required")
    ensure_collection()
    qdrant.delete(collection_name=coon.COLLECTION_NAME,
                  points_selector=models.FilterSelector(filter=_doc_filter(name, owner)), wait=True)


def count_chunks(name, owner) -> int:
    ensure_collection()
    return qdrant.count(collection_name=coon.COLLECTION_NAME, count_filter=_doc_filter(name, owner),
                        exact=True).count


def ingest(folder):
    total = 0
    for path in Path(folder).iterdir():
        if path.is_file() and path.suffix.lower() in {".txt", ".md", ".pdf"}:
            n = ingest_file(path)
            print(f"{path.name}: {n} chunks")
            total += n
    print(f"Done. {total} chunks stored.")


def retrieve(question: str, owner=None):
    ensure_collection()
    flt = None
    if owner:  # a user's own chunks, plus older chunks that have no owner
        flt = models.Filter(should=[
            models.FieldCondition(key="owner", match=models.MatchValue(value=owner)),
            models.IsEmptyCondition(is_empty=models.PayloadField(key="owner")),
        ])
    hits = qdrant.query_points(collection_name=coon.COLLECTION_NAME, query=embed([question])[0],
                               limit=coon.TOP_K, query_filter=flt).points
    return [h.payload for h in hits]


def ask(question: str, owner=None) -> dict:
    docs = retrieve(question, owner)
    if not docs:
        return {"answer": "I don't know. No documents have been ingested yet.", "sources": []}
    context = "\n\n---\n\n".join(f"[{d['source']}]\n{d['text']}" for d in docs)
    messages = [
        ("system", "Answer the question using only the provided context. "
                   "If the context doesn't contain the answer, say you don't know."),
        ("human", f"Context:\n{context}\n\nQuestion: {question}"),
    ]
    try:
        answer = llm.invoke(messages).text
    except Exception as e:
        print(f"LLM ERROR ({type(e).__name__}): {e}")
        return {"answer": f"ERROR ({type(e).__name__}): {str(e)[:300]}", "sources": []}
    return {"answer": answer, "sources": sorted({d["source"] for d in docs})}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "ingest" and len(sys.argv) > 2:
        ingest(sys.argv[2])
    elif cmd == "ask" and len(sys.argv) > 2:
        print(ask(" ".join(sys.argv[2:]))["answer"])
    elif cmd == "chat":
        while (q := input("\nYou: ").strip()) not in {"", "exit", "quit"}:
            print("\nBot:", ask(q)["answer"])
    else:
        print("Usage: python rag.py ingest <folder> | ask <question> | chat")


if __name__ == "__main__":
    main()