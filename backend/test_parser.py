from app.services.resume_parser import extract_resume_text

file_path = "uploads/resumes/add38633-d0aa-47d8-91bc-30baef1b2c72.pdf"

text = extract_resume_text(file_path)

print("========== EXTRACTED RESUME TEXT ==========")
print(text)
