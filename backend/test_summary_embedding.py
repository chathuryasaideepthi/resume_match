
from app.services.embedding_service import generate_summary_embedding

summary = """
Python Backend Developer with experience in FastAPI,
PostgreSQL, React and Docker. Developed REST APIs
and employee management dashboards.
"""

embedding = generate_summary_embedding(summary)

print("Embedding dimensions:", len(embedding))
print("First 5 values:", embedding[:5])
