# from sentence_transformers import SentenceTransformer

# model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# def generate_embedding(text: str):
#     embedding = model.encode(text)
#     return embedding

# def generate_embeddings_for_chunks(chunks):
#     for chunk in chunks:
#         chunk["embedding"] = generate_embedding(
#             chunk["chunk_text"]
#         )

#     return chunks



from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


def generate_embedding(text: str):
    embedding = model.encode(text)
    return embedding


def generate_summary_embedding(summary: str):
    if not summary or not summary.strip():
        raise ValueError("Summary cannot be empty")

    return generate_embedding(summary)


# Keep this function during migration.
def generate_embeddings_for_chunks(chunks):
    for chunk in chunks:
        chunk["embedding"] = generate_embedding(
            chunk["chunk_text"]
        )

    return chunks
