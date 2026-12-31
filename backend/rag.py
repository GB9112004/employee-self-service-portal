import hashlib
import math
from pathlib import Path
import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parent
PDF_PATH = BASE_DIR / "data" / "hr_policy.pdf"
CHROMA_DIR = BASE_DIR / "chroma_data"
COLLECTION_NAME = "hr_policy_docs"


class SimpleHashEmbeddingFunction(EmbeddingFunction[Documents]):
    def __init__(self, dim: int = 384):
        self.dim = dim

    def __call__(self, input: Documents) -> Embeddings:
        vectors: Embeddings = []
        for text in input:
            vec = [0.0] * self.dim
            tokens = text.lower().split()
            for tok in tokens:
                digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
                idx = int.from_bytes(digest, "little") % self.dim
                vec[idx] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


EMBED_FN = SimpleHashEmbeddingFunction()


def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks


def get_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=EMBED_FN,
    )


def ingest_hr_pdf(force_rebuild: bool = False) -> int:
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"Missing HR PDF at {PDF_PATH}")

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    if force_rebuild:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=EMBED_FN,
    )
    if collection.count() > 0 and not force_rebuild:
        return collection.count()

    reader = PdfReader(str(PDF_PATH))
    ids, documents, metadatas = [], [], []

    for page_num, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        for idx, chunk in enumerate(_chunk_text(page_text)):
            ids.append(f"hr_policy_p{page_num}_c{idx}")
            documents.append(chunk)
            metadatas.append(
                {
                    "source": PDF_PATH.name,
                    "page": page_num,
                    "chunk_index": idx,
                }
            )

    if documents:
        collection.add(ids=ids, documents=documents, metadatas=metadatas)

    return len(documents)


def retrieve_policy_chunks(question: str, top_k: int = 4) -> list[dict]:
    collection = get_collection()
    if collection.count() == 0:
        ingest_hr_pdf()

    results = collection.query(query_texts=[question], n_results=top_k)
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    matches = []
    for doc, meta in zip(docs, metas):
        matches.append(
            {
                "text": doc,
                "source": meta.get("source", "hr_policy.pdf"),
                "page": meta.get("page"),
            }
        )
    return matches
