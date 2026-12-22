import random
import uuid

from faker import Faker
from app.database.connection import get_connection
from app.services.embedding_service import model
from pgvector.psycopg import register_vector


fake = Faker()
random.seed(42)
Faker.seed(42)

# Target total synthetic candidates
TARGET_CANDIDATES = 100000

# Process data in batches
INSERT_BATCH_SIZE = 500
EMBEDDING_BATCH_SIZE = 64

SKILLS = [
    "Python", "Java", "JavaScript", "React",
    "Node.js", "FastAPI", "Django", "Express",
    "PostgreSQL", "MongoDB", "MySQL", "Docker",
    "AWS", "HTML", "CSS", "TypeScript",
    "Machine Learning", "REST API", "Git", "Redis"
]

LOCATIONS = [
    "Hyderabad", "Bangalore", "Chennai",
    "Pune", "Mumbai", "Delhi",
    "Kolkata", "Vijayawada", "Visakhapatnam"
]

EDUCATION = [
    "B.Tech in Computer Science",
    "B.Tech in Information Technology",
    "M.Tech in Computer Science",
    "B.Sc in Computer Science",
    "MCA"
]


def get_existing_test_count():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*)
                FROM users
                WHERE is_test_data = TRUE
            """)

            return cur.fetchone()[0]

    finally:
        conn.close()


def generate_candidate():
    name = fake.name()

    email = (
        f"test_{uuid.uuid4().hex[:12]}"
        "@resumematch.test"
    )

    experience = round(random.uniform(0, 15), 1)
    location = random.choice(LOCATIONS)
    education = random.choice(EDUCATION)

    candidate_skills = random.sample(
        SKILLS,
        random.randint(4, 8)
    )

    summary = (
        f"{name} is a software developer with "
        f"{experience} years of experience. "
        f"Education: {education}. "
        f"Location: {location}. "
        f"Technical skills include "
        f"{', '.join(candidate_skills)}. "
        f"Experienced in software development, "
        f"application development and building "
        f"reliable software solutions."
    )

    return {
        "name": name,
        "email": email,
        "experience": experience,
        "location": location,
        "education": education,
        "skills": candidate_skills,
        "summary": summary
    }


def generate_embeddings(candidates):
    summaries = [
        candidate["summary"]
        for candidate in candidates
    ]

    embeddings = model.encode(
        summaries,
        batch_size=EMBEDDING_BATCH_SIZE,
        show_progress_bar=False,
        normalize_embeddings=True
    )

    return embeddings


def insert_candidates(candidates, embeddings):

    if len(candidates) != len(embeddings):
        raise ValueError(
            "Candidate and embedding counts do not match"
        )

    conn = get_connection()

    try:
        register_vector(conn)

        with conn.cursor() as cur:

            for candidate, embedding in zip(
                candidates,
                embeddings
            ):

                # 1. Insert user
                cur.execute(
                    """
                    INSERT INTO users
                        (name, email, password_hash, role, is_test_data)
                    VALUES (%s, %s, %s, %s, TRUE)
                    RETURNING id
                    """,
                    (
                        candidate["name"],
                        candidate["email"],
                        "SYNTHETIC_TEST_ACCOUNT_NOT_FOR_LOGIN",
                        "candidate"
                    )
                )

                user_id = cur.fetchone()[0]

                # 2. Insert candidate profile
                cur.execute(
                    """
                    INSERT INTO candidate_profiles
                        (user_id, location, education, experience_years)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        candidate["location"],
                        candidate["education"],
                        candidate["experience"]
                    )
                )

                # 3. Insert resume
                filename = (
                    f"synthetic_{uuid.uuid4().hex}.txt"
                )

                cur.execute(
                    """
                    INSERT INTO resumes
                        (
                            candidate_id,
                            original_filename,
                            stored_filename,
                            file_path,
                            file_type,
                            extracted_text,
                            summary,
                            summary_embedding,
                            parsed_at
                        )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s,
                        CURRENT_TIMESTAMP
                    )
                    RETURNING id
                    """,
                    (
                        user_id,
                        filename,
                        filename,
                        "synthetic-test-data",
                        "txt",
                        candidate["summary"],
                        candidate["summary"],
                        embedding
                    )
                )

                resume_id = cur.fetchone()[0]

                # 4. Insert skills
                skill_values = [
                    (
                        user_id,
                        resume_id,
                        skill,
                        "resume"
                    )
                    for skill in candidate["skills"]
                ]

                cur.executemany(
                    """
                    INSERT INTO candidate_skills
                        (candidate_id, resume_id, skill_name, source)
                    VALUES (%s, %s, %s, %s)
                    """,
                    skill_values
                )

        # Commit this batch only
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def refresh_database_statistics():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("ANALYZE resumes")
            cur.execute("ANALYZE candidate_skills")
            cur.execute("ANALYZE candidate_profiles")
            cur.execute("ANALYZE users")

        conn.commit()

        print("Database statistics refreshed.")

    finally:
        conn.close()


def main():

    print("\n========== SYNTHETIC DATA GENERATOR ==========")

    existing_count = get_existing_test_count()

    print("Existing synthetic candidates:", existing_count)
    print("Target synthetic candidates:", TARGET_CANDIDATES)

    if existing_count >= TARGET_CANDIDATES:
        print("Target already reached. Nothing to generate.")
        return

    remaining = TARGET_CANDIDATES - existing_count

    print("Candidates remaining:", remaining)

    inserted = 0

    while inserted < remaining:

        current_batch_size = min(
            INSERT_BATCH_SIZE,
            remaining - inserted
        )

        print(
            f"\nGenerating batch: "
            f"{inserted + current_batch_size}/{remaining}"
        )

        # Generate candidate data
        candidates = [
            generate_candidate()
            for _ in range(current_batch_size)
        ]

        # Generate embeddings
        embeddings = generate_embeddings(candidates)

        # Insert and commit this batch
        insert_candidates(candidates, embeddings)

        inserted += current_batch_size

        print(
            f"Successfully inserted: "
            f"{inserted}/{remaining}"
        )

        print(
            f"Total synthetic candidates: "
            f"{existing_count + inserted}/{TARGET_CANDIDATES}"
        )

    refresh_database_statistics()

    final_count = get_existing_test_count()

    print("\n========== FINAL VERIFICATION ==========")
    print("Previous count:", existing_count)
    print("New candidates:", inserted)
    print("Final synthetic count:", final_count)

    if final_count >= TARGET_CANDIDATES:
        print("SUCCESS: Target reached!")
    else:
        print("WARNING: Target not reached.")


if __name__ == "__main__":
    main()
