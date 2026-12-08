"""Streamlit interface for the Resume Parser."""
import json
from pathlib import Path
import tempfile

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Resume Parser", page_icon="📄", layout="wide")
st.title("Resume Parser")
st.caption("Extract and review candidate information from PDF and DOCX documents.")
st.info("Use synthetic or anonymized resumes for demonstrations. Files are processed temporarily; exports are downloaded on demand.")

try:
    from parser import parse_resume
except RuntimeError as exc:
    st.error(str(exc))
    st.stop()

uploaded = st.file_uploader("Upload a resume", type=["pdf", "docx"])
if uploaded is None:
    st.markdown("**Supported formats:** Text-based PDF and DOCX")
    st.stop()

try:
    with st.spinner("Extracting resume information..."):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ("resume" + Path(uploaded.name).suffix.lower())
            path.write_bytes(uploaded.getvalue())
            parsed = parse_resume(path)

    st.success("Extraction complete. Review the results for accuracy.")
    left, right = st.columns(2)
    left.metric("Skills identified", len(parsed["skills"]))
    right.metric("Sections identified", len(parsed["sections"]))
    details, sections, raw = st.tabs(["Candidate details", "Resume sections", "Extracted text"])
    with details:
        st.subheader(parsed.get("name") or "Name not detected")
        for field in ("emails", "phones", "skills", "education"):
            st.markdown("**" + field.capitalize() + "**")
            st.write(", ".join(parsed.get(field) or []) or "Not detected")
    with sections:
        if not parsed["sections"]:
            st.info("No recognized section headings found.")
        for heading, value in parsed["sections"].items():
            with st.expander(heading.title()):
                st.text(value)
    with raw:
        st.text(parsed["raw_text"])

    st.subheader("Export results")
    row = {key: ", ".join(value) if isinstance(value, list) else value
           for key, value in parsed.items() if key in ("name", "emails", "phones", "skills", "education")}
    # Prevent spreadsheet formula interpretation of untrusted resume text.
    for key, value in row.items():
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            row[key] = "'" + value
    left, right = st.columns(2)
    left.download_button("Download JSON", json.dumps(parsed, indent=2, ensure_ascii=False),
                         "parsed_resume.json", "application/json")
    right.download_button("Download CSV", pd.DataFrame([row]).to_csv(index=False),
                          "parsed_resume.csv", "text/csv")
except ValueError as exc:
    st.error(str(exc))
except Exception:
    st.error("Unable to read this document. Please upload a valid, unencrypted PDF or DOCX file.")
