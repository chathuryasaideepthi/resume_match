
from app.services.search_service import search_resumes


query = input("Enter recruiter search query: ")

results = search_resumes(query)

print("\n========== SEARCH RESULTS ==========")

if not results:
    print("No matching resumes found.")

else:
    for index, result in enumerate(results, start=1):

        print(f"\n----- Result {index} -----")

        print("Candidate:", result["candidate_name"])
        print("Email:", result["candidate_email"])
        print("Resume ID:", result["resume_id"])
        print("Section:", result["section_name"])
        print("Similarity:", result["similarity_score"], "%")
        print("Content:", result["chunk_text"])
