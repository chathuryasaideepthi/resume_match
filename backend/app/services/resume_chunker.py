import re

SECTION_HEADINGS = {
    "SUMMARY": "Summary",
    "PROFESSIONAL SUMMARY": "Summary",
    "CAREER OBJECTIVE": "Objective",
    "OBJECTIVE": "Objective",
    "EDUCATION": "Education",
    "PROJECTS": "Projects",
    "TECHNICAL SKILLS": "Technical Skills",
    "SKILLS": "Technical Skills",
    "EXPERIENCE": "Experience",
    "WORK EXPERIENCE": "Experience",
    "INTERNSHIP": "Internship",
    "INTERNSHIPS": "Internship",
    "ACHIEVEMENTS": "Achievements",
    "CERTIFICATIONS": "Certifications",
    "CERTIFICATES": "Certifications"
}

def split_into_sections(resume_text: str):

    lines = resume_text.splitlines()

    sections = []
    current_section = None
    current_content = []
    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            continue
        heading = cleaned_line.upper().strip(" :")
        if heading in SECTION_HEADINGS:
            if current_section and current_content:
                sections.append({
                    "section_name": current_section,
                    "content": "\n".join(current_content)
                })

            current_section = SECTION_HEADINGS[heading]
            current_content = []
        elif current_section:
            current_content.append(cleaned_line)
    if current_section and current_content:
        sections.append({
            "section_name": current_section,
            "content": "\n".join(current_content)
        })

    return sections

def split_projects(project_text: str):

    lines = project_text.splitlines()
    projects = []
    current_project = []
    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            continue
        # A project title is identified by the pipe separator
        if "|" in cleaned_line:
            # Save the previous project
            if current_project:
                projects.append(" ".join(current_project))
            # Start a new project
            current_project = [cleaned_line]
        else:
            # Add description to the current project
            if current_project:
                current_project.append(cleaned_line)
    # Save the last project
    if current_project:
        projects.append(" ".join(current_project))
    return projects

def split_text_into_chunks(
    text: str,
    chunk_size: int,
    overlap: int
):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk_text = " ".join(words[start:end])
        chunks.append(chunk_text)
        if end >= len(words):
            break
        start = end - overlap
    return chunks

def create_chunks(
    resume_text: str,
    chunk_size: int = 200,
    overlap: int = 30
):
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap")
    sections = split_into_sections(resume_text)
    chunks = []
    chunk_index = 0
    for section in sections:
        section_name = section["section_name"]
        # Handle each project separately
        if section_name == "Projects":
            content_blocks = split_projects(section["content"])
        else:
            content_blocks = [section["content"]]
        for content in content_blocks:
            text_chunks = split_text_into_chunks(
                content,
                chunk_size,
                overlap
            )
            for text_chunk in text_chunks:
                chunks.append({
                    "chunk_index": chunk_index,
                    "section_name": section_name,
                    "chunk_text": f"{section_name}\n{text_chunk}"
                })
                chunk_index += 1
    return chunks
