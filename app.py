# app.py
import streamlit as st
from parser import parse_resume, save_parsed
import tempfile
import os
import json

st.set_page_config(page_title="Resume Parser", layout="centered")
st.title("Resume Parser (NLP)")

uploaded = st.file_uploader("Upload PDF or DOCX resume", type=["pdf", "docx"])
if uploaded:
    # write uploaded file to temp file
    suffix = os.path.splitext(uploaded.name)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded.getbuffer())
        tmp_path = tmp.name

    st.info("Parsing...")

    try:
        parsed = parse_resume(tmp_path)
        st.success("Parsed successfully!")
        # show main fields
        st.subheader("Key fields")
        st.write("**Name:**", parsed.get("name"))
        st.write("**Emails:**", parsed.get("emails"))
        st.write("**Phones:**", parsed.get("phones"))
        st.write("**Skills:**", parsed.get("skills"))
        st.write("**Education:**", parsed.get("education"))

        st.subheader("Sections found")
        st.json(parsed.get("sections"))

        # Save outputs
        json_path, csv_path = save_parsed(parsed, filename_prefix=os.path.splitext(uploaded.name)[0])
        st.write("Saved:", json_path, csv_path)
    except Exception as e:
        st.error("Error parsing resume: " + str(e))

