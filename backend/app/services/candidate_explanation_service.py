from app.services.gemini_service import generate_response

def generate_candidate_explanation(
    search_query: str,
    candidate: dict,
    required_skills: list = None
):
    required_skills = required_skills or []

    prompt = f"""
            You are an AI assistant for a resume screening application
            called ResumeMatch.
            Analyze the candidate using ONLY the information provided below.
            RECRUITER SEARCH QUERY:
            {search_query}
            REQUIRED SKILLS:
            {required_skills}
            CANDIDATE INFORMATION:
            Name: {candidate.get("candidate_name")}
            Experience: {candidate.get("experience_years")} years
            Location: {candidate.get("location")}
            Similarity Score: {candidate.get("similarity_score")}%
            RESUME SECTION:
            {candidate.get("section_name")}
            RESUME CONTENT:
            {candidate.get("chunk_text")}
            INSTRUCTIONS:
            1. Explain why this candidate matches the search query.
            2. Identify relevant skills supported by the resume.
            3. Mention evidence from the provided resume content.
            4. Identify missing requirements only when the supplied
            information is sufficient to establish they are missing.
            5. If information is unavailable, clearly say so.
            6. Never invent skills, experience, projects or qualifications.
            7. Do not treat the similarity score as a probability of hiring.
            Return the explanation using these headings:
            Match Summary:
            Relevant Skills:
            Resume Evidence:
            Missing or Unverified Requirements:
            Overall Assessment:
            """
    explanation = generate_response(prompt)

    return explanation.strip() if explanation else (
        "Unable to generate candidate explanation."
    )
