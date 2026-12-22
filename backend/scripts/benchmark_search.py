
import time
import statistics

from app.services.search_service import search_resumes
from app.database.connection import get_connection


WARMUP_RUNS = 2
TEST_RUNS = 10

TEST_CASES = [
    {
        "name": "Skills Only",
        "query": "Python React developer",
        "skills": ["Python", "React"],
        "min_experience": None,
        "location": None
    },
    {
        "name": "Skills + Experience",
        "query": "Python React developer",
        "skills": ["Python", "React"],
        "min_experience": 5,
        "location": None
    },
    {
        "name": "Skills + Location",
        "query": "Python React developer",
        "skills": ["Python", "React"],
        "min_experience": None,
        "location": "Vijayawada"
    }
]


def get_dataset_count():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*)
                FROM resumes
                WHERE summary_embedding IS NOT NULL
            """)

            return cur.fetchone()[0]

    finally:
        conn.close()


def run_search(test_case):
    return search_resumes(
        query=test_case["query"],
        skills=test_case["skills"],
        min_experience=test_case["min_experience"],
        location=test_case["location"]
    )


def test_search_quality(test_case):
    print("\n========================================")
    print("SEARCH QUALITY TEST:", test_case["name"])
    print("========================================")

    results = run_search(test_case)

    print("Total candidates:", len(results))

    all_skills_valid = True

    for candidate in results:
        candidate_skills = {
            skill.casefold()
            for skill in candidate["skills"]
        }

        has_required_skills = all(
            skill.casefold() in candidate_skills
            for skill in test_case["skills"]
        )

        if not has_required_skills:
            all_skills_valid = False

        print("\nCandidate:", candidate["candidate_name"])
        print("Candidate ID:", candidate["candidate_id"])
        print("Skills:", candidate["skills"])
        print("Experience:", candidate["experience_years"])
        print("Location:", candidate["location"])
        print("Similarity:", candidate["similarity_score"])
        print("Required skills valid:", has_required_skills)

    candidate_ids = [
        candidate["candidate_id"]
        for candidate in results
    ]

    unique_count = len(set(candidate_ids))

    print("\n---------- VALIDATION SUMMARY ----------")

    print("Total results:", len(results))
    print("Unique candidates:", unique_count)
    print("Duplicate candidate IDs:", len(candidate_ids) != unique_count)

    print(
        "Required skills validation:",
        "PASS" if all_skills_valid else "FAIL"
    )

    min_experience = test_case["min_experience"]

    if min_experience is not None:
        experience_valid = all(
            candidate["experience_years"] is not None
            and candidate["experience_years"] >= min_experience
            for candidate in results
        )

        print(
            "Experience validation:",
            "PASS" if experience_valid else "FAIL"
        )

    location = test_case["location"]

    if location:
        location_valid = all(
            candidate["location"] is not None
            and location.casefold() in candidate["location"].casefold()
            for candidate in results
        )

        print(
            "Location validation:",
            "PASS" if location_valid else "FAIL"
        )

    return results


def benchmark(test_case):
    print("\n========================================")
    print("PERFORMANCE TEST:", test_case["name"])
    print("========================================")

    for _ in range(WARMUP_RUNS):
        run_search(test_case)

    timings = []
    results = []

    for i in range(TEST_RUNS):
        start = time.perf_counter()

        results = run_search(test_case)

        elapsed = (time.perf_counter() - start) * 1000
        timings.append(elapsed)

        print(
            f"Run {i + 1}: {elapsed:.2f} ms | "
            f"Results: {len(results)}"
        )

    print("\n---------- BENCHMARK RESULTS ----------")

    print("Results returned:", len(results))
    print(f"Average: {statistics.mean(timings):.2f} ms")
    print(f"Median: {statistics.median(timings):.2f} ms")
    print(f"Minimum: {min(timings):.2f} ms")
    print(f"Maximum: {max(timings):.2f} ms")


def main():
    print("\n========== RESUMEMATCH SEARCH TESTING ==========")

    dataset_count = get_dataset_count()

    print("Dataset:", dataset_count, "embedded resumes")
    print("Warm-up runs:", WARMUP_RUNS)
    print("Benchmark runs:", TEST_RUNS)

    for test_case in TEST_CASES:
        test_search_quality(test_case)
        benchmark(test_case)

    print("\n========== ALL TESTS COMPLETED ==========")


if __name__ == "__main__":
    main()
