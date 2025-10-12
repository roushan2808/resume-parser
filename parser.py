# parser.py
import re
import os
import json
import pdfplumber
from docx import Document
import pandas as pd
import spacy
from spacy.matcher import PhraseMatcher

# load spaCy
try:
    nlp = spacy.load("en_core_web_sm")
except:
    raise SystemExit("Run: python -m spacy download en_core_web_sm")

# Simple skills database (extend this or import from CSV)
SKILLS_DB = [
    "python", "java", "c++", "c#", "javascript", "html", "css",
    "sql", "nosql", "mongodb", "mysql", "postgresql",
    "pandas", "numpy", "scikit-learn", "tensorflow", "keras",
    "machine learning", "deep learning", "nlp", "opencv",
    "aws", "azure", "gcp", "docker", "kubernetes",
    "git", "flask", "django", "react", "angular", "nodejs",
    "excel", "power bi", "tableau"
]

# PhraseMatcher for skills (case-insensitive)
matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
patterns = [nlp.make_doc(skill) for skill in SKILLS_DB]
matcher.add("SKILLS", patterns)


def extract_text_from_pdf(path):
    text = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text.append(page_text)
    return "\n".join(text)


def extract_text_from_docx(path):
    doc = Document(path)
    return "\n".join([para.text for para in doc.paragraphs])


def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(path)
    elif ext in [".docx", ".doc"]:
        return extract_text_from_docx(path)
    else:
        raise ValueError("Unsupported file format: " + ext)


def clean_text(text):
    text = re.sub(r'\r', '\n', text)
    text = re.sub(r'\n\s+\n', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    return text.strip()


def extract_emails(text):
    return re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text)


def extract_phone_numbers(text):
    # rough phone capture then filter for digits length >= 10
    def extract_phone_numbers(text):
    # match numbers with optional +, spaces, -, (), and at least 10 digits total
        raw = re.findall(r'\+?\d[\d\-\s\(\)]{7,}\d', text)
        phones = []
        for p in raw:
            digits = re.sub(r'\D', '', p)
            # must be between 10 and 15 digits (international formats), not just 4-digit years
            if 10 <= len(digits) <= 15:
                # exclude years like 19xx, 20xx
                if not re.match(r'^(19|20)\d{2}$', digits):
                    phones.append(p.strip())
        return list(dict.fromkeys(phones))



def extract_name(text):
    # Look near top of resume for PERSON entities
    head = "\n".join(text.splitlines()[:10])  # first 10 lines
    doc = nlp(head)
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text
    # fallback: first non-empty line
    for line in head.splitlines():
        if line.strip():
            return line.strip()
    return None


def extract_skills(text):
    doc = nlp(text)
    matches = matcher(doc)
    skills = set()
    for match_id, start, end in matches:
        skills.add(doc[start:end].text)
    # also try simple keyword search for items from SKILLS_DB not matched as phrases
    text_lower = text.lower()
    for skill in SKILLS_DB:
        if skill.lower() in text_lower:
            skills.add(skill)
    return sorted(skills)


EDU_KEYWORDS = [
    'b.tech', 'bachelor', 'b.e', 'm.tech', 'master', 'b.sc', 'm.sc', 'phd', 'mba', 'degree', 'high school',
    'secondary', '10th', '12th', 'diploma'
]


def extract_education(text):
    educations = []
    for kw in EDU_KEYWORDS:
        pattern = re.compile(r"([A-Za-z0-9\,\-\s\/\(\)]+(?:%s)[\w\.\,\s\-\/\(\)]{0,80})" % re.escape(kw), re.IGNORECASE)
        for match in pattern.findall(text):
            educations.append(match.strip())
    return list(dict.fromkeys(educations))


def extract_sections(text):
    """
    Find common sections like Experience, Projects, Education, Skills
    by scanning lines for section headings and capturing subsequent lines.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip() != ""]
    headings = ['experience', 'work experience', 'projects', 'internship', 'education', 'skills', 'certifications']
    sections = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        lower = line.lower()
        matched = None
        for h in headings:
            if h in lower and len(line.split()) <= 6:  # likely a heading
                matched = h
                break
        if matched:
            content = []
            i += 1
            while i < len(lines) and not any(h in lines[i].lower() for h in headings):
                content.append(lines[i])
                i += 1
            sections[matched] = "\n".join(content).strip()
        else:
            i += 1
    return sections


def parse_resume(path):
    raw = extract_text(path)
    text = clean_text(raw)
    parsed = {}
    parsed['raw_text'] = text
    parsed['name'] = extract_name(text)
    parsed['emails'] = extract_emails(text)
    parsed['phones'] = extract_phone_numbers(text)
    parsed['skills'] = extract_skills(text)
    parsed['education'] = extract_education(text)
    parsed['sections'] = extract_sections(text)
    return parsed


def save_parsed(parsed, out_dir="outputs", filename_prefix="parsed"):
    os.makedirs(out_dir, exist_ok=True)
    # write JSON
    json_path = os.path.join(out_dir, f"{filename_prefix}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2, ensure_ascii=False)
    # write CSV row for key fields
    df = pd.DataFrame([{
        "name": parsed.get("name"),
        "emails": ",".join(parsed.get("emails", [])),
        "phones": ",".join(parsed.get("phones", [])),
        "skills": ",".join(parsed.get("skills", [])),
        "education": "; ".join(parsed.get("education", []))
    }])
    csv_path = os.path.join(out_dir, f"{filename_prefix}.csv")
    df.to_csv(csv_path, index=False)
    return json_path, csv_path


if __name__ == "__main__":
    # quick local test: put a PDF/DOCX in sample_resumes/
    sample = "sample_resumes/example_resume.pdf"
    if os.path.exists(sample):
        out = parse_resume(sample)
        print(json.dumps(out, indent=2))
        save_parsed(out, filename_prefix="example_resume_parsed")
    else:
        print("Place a resume at sample_resumes/example_resume.pdf and run again.")

