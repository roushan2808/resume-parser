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
except OSError as exc:
    raise RuntimeError("Run: python -m spacy download en_core_web_sm") from exc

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
    elif ext == ".docx":
        return extract_text_from_docx(path)
    else:
        raise ValueError("Unsupported file format: " + ext)


def clean_text(text):
    text = re.sub(r'\r', '\n', text)
    text = re.sub(r'\n\s+\n', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    return text.strip()


def extract_emails(text):
    return list(dict.fromkeys(re.findall(r'[\w\.+-]+@[\w\.-]+\.\w+', text)))


def extract_phone_numbers(text):
    """Extract unique phone numbers without combining separate lines."""
    phones = {}
    for match in re.finditer(r'(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)', text):
        value = match.group().strip()
        digits = re.sub(r'\D', '', value)
        if 10 <= len(digits) <= 15:
            phones.setdefault(digits, value)
    return list(phones.values())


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
    doc = nlp.make_doc(text)
    return sorted({doc[start:end].text.lower() for _, start, end in matcher(doc)})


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
    """Capture content beneath exact, recognized section headings."""
    headings = {
        "experience", "work experience", "professional experience", "projects",
        "internship", "internships", "education", "skills", "technical skills",
        "certifications"
    }
    sections = {}
    current = None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        heading = line.rstrip(":").strip().lower()
        if heading in headings:
            current = heading
            sections.setdefault(current, [])
        elif current is not None:
            sections[current].append(line)
    return {heading: "\n".join(lines) for heading, lines in sections.items()}


def parse_resume(path):
    raw = extract_text(path)
    text = clean_text(raw)
    if not text:
        raise ValueError("No readable text found. Scanned PDFs require OCR.")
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

