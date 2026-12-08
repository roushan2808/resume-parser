# Resume Parser

A Python and Streamlit application for extracting structured information from PDF and DOCX resumes using natural language processing and regular expressions.

## Features

- Upload PDF and DOCX documents.
- Extract names, email addresses, phone numbers, skills and education.
- Identify resume sections such as experience, projects and certifications.
- Export structured information in JSON and CSV formats.

## Technology stack

Python · Streamlit · spaCy · pdfplumber · python-docx · pandas

## Getting started

Use Python 3.11 or 3.12 and a virtual environment.

```bash
git clone https://github.com/roushan2808/resume-parser.git
cd resume-parser
python -m venv .venv
```

Activate the environment using `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\activate` in Windows Command Prompt.

```bash
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m streamlit run app.py
```

Open the local URL displayed by Streamlit and upload a sample resume.

## Project structure

| File | Purpose |
| --- | --- |
| app.py | Streamlit interface |
| parser.py | Document extraction, NLP and data export |
| requirements.txt | Dependencies |

## Limitations and privacy

This is a learning project, not a production hiring or candidate-ranking system. Results are heuristic and should be reviewed manually. Image-only scanned PDFs require OCR, which is not included. Use synthetic or anonymized resumes for demonstrations and do not commit personal data.

## Author

[Roushan Kumar](https://github.com/roushan2808)
