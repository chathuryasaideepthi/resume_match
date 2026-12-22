
from app.services.skill_extractor import extract_resume_information

sample_resume = """
John Doe
Python Backend Developer

Skills:
Python, FastAPI, PostgreSQL, React, Docker

Experience:
Developed REST APIs using FastAPI and PostgreSQL.
Built a React dashboard for managing employee records.
Used Docker for application deployment.

Education:
B.Tech in Computer Science.
"""

result = extract_resume_information(sample_resume)

print("\nExtracted Skills:")
print(result["skills"])

print("\nProfessional Summary:")
print(result["summary"])
