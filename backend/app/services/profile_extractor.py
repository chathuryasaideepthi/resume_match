import re

def extract_email(resume_text: str):
    pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

    match = re.search(pattern, resume_text)

    if match:
        return match.group(0)

    return None

def extract_phone(resume_text: str):
    pattern = r"\+?\d[\d\s\-()]{8,15}\d"

    match = re.search(pattern, resume_text)

    if match:
        return match.group(0).strip()

    return None