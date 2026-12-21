from app.services.skill_extractor import extract_skills

resume_text = """
Junior Civil Engineer

Technical Skills:
AutoCAD, Revit, Quantity Surveying,
BOQ Preparation, Estimation and Costing,
Site Supervision, RCC Work, Concrete Testing.
"""

skills = extract_skills(resume_text)

print("Detected Skills:")
for skill in skills:
    print("-", skill)