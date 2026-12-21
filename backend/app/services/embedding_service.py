from sentence_transformers import SentenceTransformer
# Load the model only once
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def generate_embedding(text: str):
    embedding = model.encode(text)
    return embedding

def generate_embeddings_for_chunks(chunks):
    for chunk in chunks:
        chunk["embedding"] = generate_embedding(
            chunk["chunk_text"]
        )

    return chunks