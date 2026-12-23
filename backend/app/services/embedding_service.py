from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

def generate_embedding(text: str):
    embedding = model.encode(text)
    return embedding

def generate_summary_embedding(summary: str):
    """
    Generate an embedding for a professional summary.
    Return None when the summary is unavailable.
    """

    if not summary or not summary.strip():
        return None

    return generate_embedding(summary)

def generate_embeddings_for_chunks(chunks):
    for chunk in chunks:
        chunk["embedding"] = generate_embedding(
            chunk["chunk_text"]
        )
    return chunks
