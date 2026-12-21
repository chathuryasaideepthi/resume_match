from app.services.profile_extractor import extract_email, extract_phone

resume_text = """
Rahul Kumar
Email: rahul@gmail.com
Phone: +91 9876543210

Skills: Python, SQL, React
"""

email = extract_email(resume_text)
phone = extract_phone(resume_text)

print("Extracted Email:", email)
print("Extracted Phone:", phone)