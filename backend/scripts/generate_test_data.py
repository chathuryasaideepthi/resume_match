import random
import uuid
from faker import Faker
from app.database.connection import get_connection
from app.services.embedding_service import model
from pgvector.psycopg import register_vector


fake = Faker()
random.seed(42)
Faker.seed(42)


# ==========================================
# GENERATOR CONFIGURATION
# ==========================================

# Target: 10 lakh synthetic resumes
TARGET_SYNTHETIC_RESUMES = 1_000_000

# Process records in batches
INSERT_BATCH_SIZE = 500
EMBEDDING_BATCH_SIZE = 64


# ==========================================
# ROLE-BASED SKILLS
# ==========================================

ROLE_SKILLS = {
    "backend": [
        "Python", "Java", "Node.js", "FastAPI",
        "Django", "Flask", "Spring Boot", "Express",
        "REST API", "GraphQL", "Microservices",
        "PostgreSQL", "MySQL", "MongoDB",
        "Redis", "Kafka", "RabbitMQ", "Celery",
        "SQL", "Git", "Docker", "AWS"
    ],

    "frontend": [
        "JavaScript", "TypeScript", "React",
        "Angular", "Vue.js", "HTML", "CSS",
        "Redux", "Next.js", "Bootstrap",
        "Responsive Design", "Webpack",
        "Vite", "Jest", "Cypress", "Figma",
        "SASS", "Material UI"
    ],

    "fullstack": [
        "Python", "JavaScript", "TypeScript",
        "React", "Node.js", "Express",
        "FastAPI", "Django", "HTML", "CSS",
        "PostgreSQL", "MongoDB", "REST API",
        "Redis", "Docker", "Git", "AWS",
        "Next.js", "Redux"
    ],

    "data_engineering": [
        "Python", "SQL", "Apache Spark",
        "PySpark", "Apache Airflow", "Kafka",
        "ETL", "Data Warehousing", "Snowflake",
        "Databricks", "PostgreSQL", "AWS",
        "Azure", "BigQuery", "Redshift",
        "Hadoop", "dbt", "Data Pipelines"
    ],

    "machine_learning": [
        "Python", "Machine Learning",
        "Deep Learning", "TensorFlow",
        "PyTorch", "Scikit-learn",
        "NLP", "Computer Vision",
        "Pandas", "NumPy", "Generative AI",
        "RAG", "LLMs", "Hugging Face",
        "OpenCV", "Keras", "Jupyter",
        "Statistics"
    ],

    "devops": [
        "Linux", "Docker", "Kubernetes",
        "AWS", "Azure", "GCP",
        "Jenkins", "GitHub Actions",
        "Terraform", "Ansible",
        "CI/CD", "Prometheus", "Grafana",
        "Git", "Shell Scripting",
        "Nginx", "Monitoring"
    ],

    "database": [
        "PostgreSQL", "MySQL", "MongoDB",
        "Redis", "Oracle", "SQL Server",
        "Database Design", "Query Optimization",
        "Database Administration",
        "SQL", "PL/SQL", "pgvector",
        "Indexing", "Data Modeling"
    ],

    "mobile": [
        "Android", "Kotlin", "Java",
        "Flutter", "Dart", "React Native",
        "Swift", "iOS Development",
        "Firebase", "REST API",
        "SQLite", "Mobile UI Design",
        "Android Studio", "Git"
    ]
}


ROLE_TITLES = {
    "backend": "Backend Developer",
    "frontend": "Frontend Developer",
    "fullstack": "Full Stack Developer",
    "data_engineering": "Data Engineer",
    "machine_learning": "Machine Learning Engineer",
    "devops": "DevOps Engineer",
    "database": "Database Engineer",
    "mobile": "Mobile Application Developer"
}


ROLE_RESPONSIBILITIES = {
    "backend": [
        "developing scalable backend services and REST APIs",
        "building server-side applications and database integrations",
        "designing reliable application architectures"
    ],

    "frontend": [
        "building responsive and interactive web applications",
        "developing reusable frontend components",
        "improving web application usability and performance"
    ],

    "fullstack": [
        "developing end-to-end web applications",
        "integrating frontend applications with backend services",
        "building and maintaining full-stack application features"
    ],

    "data_engineering": [
        "building scalable data pipelines and ETL workflows",
        "processing and transforming large datasets",
        "developing reliable data integration systems"
    ],

    "machine_learning": [
        "developing machine learning models and intelligent applications",
        "preparing datasets and evaluating predictive models",
        "building AI-powered data processing solutions"
    ],

    "devops": [
        "automating deployment and infrastructure workflows",
        "maintaining cloud infrastructure and CI/CD pipelines",
        "improving application reliability and monitoring"
    ],

    "database": [
        "designing and optimizing relational databases",
        "improving database performance and query execution",
        "managing database schemas, indexing and data integrity"
    ],

    "mobile": [
        "developing mobile applications for Android and iOS",
        "building mobile application interfaces and integrations",
        "maintaining reliable cross-platform mobile applications"
    ]
}


# ==========================================
# LOCATIONS
# ==========================================

LOCATIONS = [
    "Hyderabad", "Bangalore", "Chennai", "Pune",
    "Mumbai", "Delhi", "Kolkata", "Vijayawada",
    "Visakhapatnam", "Ahmedabad", "Jaipur",
    "Kochi", "Coimbatore", "Mysore", "Mangalore",
    "Thiruvananthapuram", "Noida", "Gurugram",
    "Indore", "Bhopal", "Nagpur", "Surat",
    "Vadodara", "Lucknow", "Kanpur",
    "Chandigarh", "Mohali", "Bhubaneswar",
    "Guwahati", "Patna", "Ranchi", "Dehradun",
    "Nashik", "Chhatrapati Sambhajinagar",
    "Tirupati", "Warangal", "Guntur", "Nellore",
    "Kurnool", "Rajahmundry", "Kakinada",
    "Anantapur", "Srikakulam", "Ongole",
    "Madurai", "Salem", "Tiruchirappalli",
    "Erode", "Hubli", "Belagavi"
]


# ==========================================
# EDUCATION
# ==========================================

EDUCATION = [
    "B.Tech in Computer Science",
    "B.Tech in Information Technology",
    "B.Tech in Electronics and Communication",
    "M.Tech in Computer Science",
    "M.Tech in Data Science",
    "B.Sc in Computer Science",
    "B.Sc in Information Technology",
    "MCA",
    "M.Sc in Computer Science",
    "B.E. in Computer Engineering"
]


# ==========================================
# PROJECT EXAMPLES
# ==========================================

PROJECTS = [
    "Employee Management System",
    "E-commerce Application",
    "Task Management Platform",
    "Online Recruitment Portal",
    "Inventory Management System",
    "Customer Relationship Management System",
    "Data Analytics Dashboard",
    "Machine Learning Prediction System",
    "Cloud Deployment Automation",
    "Mobile Banking Application",
    "Learning Management System",
    "Real-time Chat Application",
    "Sales Reporting Dashboard",
    "Healthcare Management Platform",
    "REST API Development Project"
]


# ==========================================
# GET EXISTING SYNTHETIC COUNTS
# ==========================================

def get_existing_test_counts():

    conn = get_connection()

    try:
        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    (
                        SELECT COUNT(*)
                        FROM users
                        WHERE is_test_data = TRUE
                    ) AS synthetic_users,

                    (
                        SELECT COUNT(*)
                        FROM resumes r
                        JOIN users u
                            ON u.id = r.candidate_id
                        WHERE u.is_test_data = TRUE
                    ) AS synthetic_resumes,

                    (
                        SELECT COUNT(*)
                        FROM users u
                        WHERE u.is_test_data = TRUE
                        AND NOT EXISTS (
                            SELECT 1
                            FROM resumes r
                            WHERE r.candidate_id = u.id
                        )
                    ) AS users_without_resume;
            """)

            row = cur.fetchone()

            return {
                "users": row[0],
                "resumes": row[1],
                "users_without_resume": row[2]
            }

    finally:
        conn.close()


# ==========================================
# GENERATE ONE SYNTHETIC CANDIDATE
# ==========================================

def generate_candidate():

    name = fake.name()

    email = (
        f"test_{uuid.uuid4().hex}"
        "@resumematch.test"
    )

    role = random.choice(list(ROLE_SKILLS.keys()))

    role_title = ROLE_TITLES[role]

    experience = round(random.uniform(0, 15), 1)

    location = random.choice(LOCATIONS)

    education = random.choice(EDUCATION)

    available_skills = ROLE_SKILLS[role]

    candidate_skills = random.sample(
        available_skills,
        random.randint(4, 8)
    )

    responsibility = random.choice(
        ROLE_RESPONSIBILITIES[role]
    )

    project = random.choice(PROJECTS)

    # Professional profile summary
    summary = (
        f"{name} is a {role_title} with "
        f"{experience} years of experience. "
        f"The candidate has an educational background in "
        f"{education} and is based in {location}. "
        f"Technical skills include "
        f"{', '.join(candidate_skills)}. "
        f"Experienced in {responsibility}. "
        f"Has worked on projects such as {project}."
    )

    # Synthetic resume text
    # No chunk records are created because the
    # current recruiter search uses summary embeddings.

    resume_text = f"""
PROFESSIONAL SUMMARY

{summary}

TECHNICAL SKILLS

{', '.join(candidate_skills)}

WORK EXPERIENCE

{role_title}
Experience: {experience} years

Responsibilities:
- {responsibility}.
- Developing and maintaining software applications.
- Collaborating with development teams.
- Testing and improving application performance.

PROJECTS

{project}

EDUCATION

{education}

LOCATION

{location}
"""

    return {
        "name": name,
        "email": email,
        "role": role,
        "experience": experience,
        "location": location,
        "education": education,
        "skills": candidate_skills,
        "summary": summary,
        "resume_text": resume_text.strip()
    }


# ==========================================
# GENERATE SUMMARY EMBEDDINGS
# ==========================================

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


# ==========================================
# INSERT CANDIDATES INTO DATABASE
# ==========================================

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

                # 1. Insert synthetic user

                cur.execute(
                    """
                    INSERT INTO users
                        (
                            name,
                            email,
                            password_hash,
                            role,
                            is_test_data
                        )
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
                        (
                            user_id,
                            location,
                            education,
                            experience_years
                        )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        candidate["location"],
                        candidate["education"],
                        candidate["experience"]
                    )
                )

                # 3. Insert synthetic resume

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
                        candidate["resume_text"],
                        candidate["summary"],
                        embedding
                    )
                )

                resume_id = cur.fetchone()[0]

                # 4. Insert candidate skills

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
                        (
                            candidate_id,
                            resume_id,
                            skill_name,
                            source
                        )
                    VALUES (%s, %s, %s, %s)
                    """,
                    skill_values
                )

        # Commit one complete batch

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


# ==========================================
# REFRESH DATABASE STATISTICS
# ==========================================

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


# ==========================================
# MAIN GENERATOR
# ==========================================

def main():

    print("\n========== SYNTHETIC DATA GENERATOR ==========")

    counts = get_existing_test_counts()

    existing_users = counts["users"]
    existing_resumes = counts["resumes"]

    print("Existing synthetic users:", existing_users)
    print("Existing synthetic resumes:", existing_resumes)
    print("Synthetic users without resumes:",
          counts["users_without_resume"])

    print(
        "Target synthetic resumes:",
        TARGET_SYNTHETIC_RESUMES
    )

    # Validate existing synthetic data relationship

    if (
        existing_users != existing_resumes
        or counts["users_without_resume"] != 0
    ):
        raise RuntimeError(
            "Synthetic user/resume counts are inconsistent. "
            "Please inspect the database before generating."
        )

    if existing_resumes >= TARGET_SYNTHETIC_RESUMES:

        print("Target already reached. Nothing to generate.")
        return

    remaining = (
        TARGET_SYNTHETIC_RESUMES - existing_resumes
    )

    print("Additional resumes to generate:", remaining)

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

        # Generate synthetic candidate information

        candidates = [
            generate_candidate()
            for _ in range(current_batch_size)
        ]

        # Generate local summary embeddings

        embeddings = generate_embeddings(candidates)

        # Insert and commit the batch

        insert_candidates(candidates, embeddings)

        inserted += current_batch_size

        print(
            f"Successfully inserted: "
            f"{inserted}/{remaining}"
        )

        print(
            f"Total synthetic resumes: "
            f"{existing_resumes + inserted}/"
            f"{TARGET_SYNTHETIC_RESUMES}"
        )

    # Refresh PostgreSQL statistics

    refresh_database_statistics()

    # Final verification

    final_counts = get_existing_test_counts()

    final_users = final_counts["users"]
    final_resumes = final_counts["resumes"]

    print("\n========== FINAL VERIFICATION ==========")

    print("Previous synthetic resumes:", existing_resumes)
    print("New synthetic resumes:", inserted)
    print("Final synthetic users:", final_users)
    print("Final synthetic resumes:", final_resumes)

    if (
        final_resumes == TARGET_SYNTHETIC_RESUMES
        and final_users == final_resumes
        and final_counts["users_without_resume"] == 0
    ):

        print("\nSUCCESS: Target reached!")

    else:

        print("\nWARNING: Please verify the database counts.")


if __name__ == "__main__":
    main()
