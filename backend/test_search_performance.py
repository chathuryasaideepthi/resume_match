import time
import statistics

from app.services.search_service import search_resumes

query = "Python backend developer with FastAPI experience"

times = []

for i in range(20):
    start = time.perf_counter()

    results = search_resumes(
        query=query,
        skills=["Python", "FastAPI"],
        min_experience=0,
        location=None
    )

    end = time.perf_counter()

    elapsed = (end - start) * 1000
    times.append(elapsed)

    print(f"Search {i + 1}: {elapsed:.2f} ms")

print("\nPerformance Results")
print("Average:", round(statistics.mean(times), 2), "ms")
print("Median:", round(statistics.median(times), 2), "ms")
print("Maximum:", round(max(times), 2), "ms")

p95 = sorted(times)[int(len(times) * 0.95) - 1]
print("P95:", round(p95, 2), "ms")