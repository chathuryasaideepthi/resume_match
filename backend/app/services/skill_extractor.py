import re

SKILL_ALIASES = {
    # IT and Software Development
    "Python": ["Python"],
    "Java": ["Java"],
    "JavaScript": ["JavaScript", "JS"],
    "TypeScript": ["TypeScript", "TS"],
    "React": ["React", "React.js", "ReactJS"],
    "Node.js": ["Node.js", "Node"],
    "Express.js": ["Express.js", "Express"],
    "HTML": ["HTML"],
    "CSS": ["CSS"],
    "Angular": ["Angular"],
    "Vue.js": ["Vue.js", "Vue"],
    "Django": ["Django"],
    "FastAPI": ["FastAPI"],
    "Flask": ["Flask"],
    "Spring Boot": ["Spring Boot"],
    "C": ["C programming"],
    "C++": ["C++"],
    "C#": ["C#"],
    ".NET": [".NET"],
    "PHP": ["PHP"],
    "SQL": ["SQL"],
    "PostgreSQL": ["PostgreSQL", "Postgres"],
    "MySQL": ["MySQL"],
    "MongoDB": ["MongoDB", "Mongo"],
    "Redis": ["Redis"],
    "Git": ["Git"],
    "REST API": ["REST API", "RESTful API"],

    # Data Science and AI
    "Machine Learning": ["Machine Learning", "ML"],
    "Deep Learning": ["Deep Learning"],
    "Artificial Intelligence": ["Artificial Intelligence", "AI"],
    "Natural Language Processing": ["Natural Language Processing", "NLP"],
    "Data Analysis": ["Data Analysis"],
    "Data Science": ["Data Science"],
    "Pandas": ["Pandas"],
    "NumPy": ["NumPy"],
    "TensorFlow": ["TensorFlow"],
    "PyTorch": ["PyTorch"],
    "Scikit-learn": ["Scikit-learn", "sklearn"],
    "Power BI": ["Power BI"],
    "Tableau": ["Tableau"],
    "Excel": ["Microsoft Excel", "Excel"],

    # Civil Engineering
    "AutoCAD": ["AutoCAD"],
    "Revit": ["Revit", "Revit Architecture"],
    "Quantity Surveying": ["Quantity Surveying"],
    "BOQ Preparation": ["BOQ Preparation", "Bill of Quantities"],
    "Estimation and Costing": ["Estimation and Costing"],
    "Site Supervision": ["Site Supervision"],
    "RCC Work": ["RCC Work", "Reinforced Cement Concrete"],
    "Concrete Testing": ["Concrete Testing"],
    "Drawing Interpretation": ["Drawing Interpretation"],

    # Mechanical Engineering
    "SolidWorks": ["SolidWorks"],
    "CATIA": ["CATIA"],
    "ANSYS": ["ANSYS"],
    "AutoCAD Mechanical": ["AutoCAD Mechanical"],
    "CNC Machining": ["CNC Machining"],
    "Thermodynamics": ["Thermodynamics"],
    "Manufacturing": ["Manufacturing"],

    # Electrical Engineering
    "MATLAB": ["MATLAB"],
    "PLC": ["PLC", "Programmable Logic Controller"],
    "SCADA": ["SCADA"],
    "Circuit Design": ["Circuit Design"],
    "Power Systems": ["Power Systems"],
    "Electrical Maintenance": ["Electrical Maintenance"],

    # Cloud and DevOps
    "AWS": ["AWS", "Amazon Web Services"],
    "Microsoft Azure": ["Microsoft Azure", "Azure"],
    "Google Cloud": ["Google Cloud", "GCP"],
    "Docker": ["Docker"],
    "Kubernetes": ["Kubernetes"],
    "Jenkins": ["Jenkins"],
    "Linux": ["Linux"],
    "CI/CD": ["CI/CD"],

    # Digital Marketing
    "SEO": ["SEO", "Search Engine Optimization"],
    "SEM": ["SEM", "Search Engine Marketing"],
    "Google Analytics": ["Google Analytics"],
    "Social Media Marketing": ["Social Media Marketing"],
    "Content Marketing": ["Content Marketing"],
    "Email Marketing": ["Email Marketing"],

    # UI/UX Design
    "Figma": ["Figma"],
    "Adobe XD": ["Adobe XD"],
    "Photoshop": ["Adobe Photoshop", "Photoshop"],
    "Illustrator": ["Adobe Illustrator", "Illustrator"],
    "Wireframing": ["Wireframing"],
    "Prototyping": ["Prototyping"],

    # Business and Management
    "Project Management": ["Project Management"],
    "Business Analysis": ["Business Analysis"],
    "Agile": ["Agile"],
    "Scrum": ["Scrum"],
    "Leadership": ["Leadership"],
    "Communication": ["Communication"],
}


def extract_skills(resume_text: str):

    detected_skills = []

    for standard_skill, aliases in SKILL_ALIASES.items():

        for alias in aliases:

            pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

            if re.search(pattern, resume_text, re.IGNORECASE):
                detected_skills.append(standard_skill)
                break

    return detected_skills
