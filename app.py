import streamlit as st
import re
import io
from pathlib import Path
from docx import Document
from pypdf import PdfReader

st.set_page_config(
    page_title="AI Legal Document Assistant",
    page_icon="⚖️",
    layout="wide"
)

st.title("⚖️ AI Legal Document Assistant")
st.write(
    "Try the live demo or upload a document. The app checks for selected "
    "spelling, wording, and formatting problems, then creates an editable copy."
)
st.info(
    "Educational prototype only: this app does not provide legal advice, "
    "check whether a contract is legally correct, or replace a lawyer."
)

SAMPLE_TEXT = """PRACTICE SERVICE AGREEMENT

This agreement is between ABC Company and XYZ Services.

The company recieved teh agreement and will review it in order to make a decision at this point in time.

The parties will comunicate about the terms of the agreement.  The final document must be reviewed before signing.

This fictional document is only for demonstrating the AI Legal Document Assistant.
"""

def extract_text(uploaded_file):
    """Read text from a TXT, DOCX, or text-based PDF file."""
    extension = Path(uploaded_file.name).suffix.lower()
    file_bytes = uploaded_file.getvalue()

    if extension == ".txt":
        return file_bytes.decode("utf-8-sig")
    if extension == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        if reader.is_encrypted:
            raise ValueError("This PDF is password protected.")
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if extension == ".docx":
        document = Document(io.BytesIO(file_bytes))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    raise ValueError("Please upload a PDF, DOCX, or TXT file.")

def review_document(original_text):
    """Apply a small set of transparent text rules and report each change."""
    revised = original_text
    changes = []
    suggestions = []

    # Longer phrases come first to avoid partial replacements causing
    # awkward wording in the middle of a sentence.
    wording_rules = [
        ("make a decision at this point in time", "make a decision now"),
        ("due to the fact that", "because"),
        ("for the purpose of", "for"),
        ("in the event that", "if"),
        ("a large number of", "many"),
        ("has the ability to", "can"),
        ("in order to", "to"),
        ("at this point in time", "now"),
        ("prior to", "before"),
        ("subsequent to", "after"),
    ]

    def preserve_initial_case(match, replacement):
        found = match.group(0)
        if found.isupper():
            return replacement.upper()
        if found[:1].isupper():
            return replacement.capitalize()
        return replacement

    for old, new in wording_rules:
        pattern = re.compile(re.escape(old), re.IGNORECASE)
        if pattern.search(revised):
            revised = pattern.sub(
                lambda match, replacement=new:
                    preserve_initial_case(match, replacement),
                revised
            )
            changes.append(f"Changed “{old}” to “{new}”.")

    spelling_rules = [
        ("recieved", "received"),
        ("teh", "the"),
        ("recieve", "receive"),
        ("seperate", "separate"),
        ("occured", "occurred"),
        ("definately", "definitely"),
        ("untill", "until"),
        ("wich", "which"),
        ("comunicate", "communicate"),
    ]

    for old, new in spelling_rules:
        pattern = re.compile(r"\b" + re.escape(old) + r"\b", re.IGNORECASE)
        if pattern.search(revised):
            revised = pattern.sub(
                lambda match, replacement=new:
                    preserve_initial_case(match, replacement),
                revised
            )
            changes.append(f"Corrected “{old}” to “{new}”.")

    if re.search(r" {2,}", revised):
        revised = re.sub(r" {2,}", " ", revised)
        changes.append("Removed extra spaces.")

    if re.search(r" +[,.!?;:]", revised):
        revised = re.sub(r" +([,.!?;:])", r"\1", revised)
        changes.append("Removed spaces before punctuation.")

    repeated = sorted(set(re.findall(
        r"\b(\w+)\s+\1\b", revised, re.IGNORECASE
    )))
    for word in repeated:
        suggestions.append(
            f"Check whether “{word}” was typed twice in a row."
        )

    sentences = re.split(r"(?<=[.!?])\s+", revised.strip())
    long_sentences = [
        sentence for sentence in sentences if len(sentence.split()) > 40
    ]
    if long_sentences:
        suggestions.append(
            f"Found {len(long_sentences)} long sentence(s). "
            "Consider splitting them into shorter sentences."
        )

    if not changes:
        suggestions.append("No programmed spelling or wording changes were needed.")
    if not suggestions:
        suggestions.append("No repeated-word or long-sentence warnings were found.")

    return revised, changes, suggestions

def create_docx(text):
    document = Document()
    document.add_heading("Revised Document", level=1)
    for paragraph in text.split("\n"):
        document.add_paragraph(paragraph)
    output = io.BytesIO()
    document.save(output)
    output.seek(0)
    return output.getvalue()

def show_results(original_text, revised_text, changes, suggestions, result_key):
    st.success("Review completed!")
    st.subheader("Review summary")
    a, b, c = st.columns(3)
    a.metric("Changes made", len(changes))
    b.metric("Suggestions", len(suggestions))
    c.metric("Original words", len(original_text.split()))

    left, right = st.columns(2)
    with left:
        st.markdown("### Original text")
        st.text_area(
            "Original document",
            value=original_text,
            height=300,
            disabled=True,
            key=f"{result_key}_original"
        )
    with right:
        st.markdown("### Revised text")
        edited = st.text_area(
            "You can edit the revised document here",
            value=revised_text,
            height=300,
            key=f"{result_key}_edited"
        )

    st.markdown("### What changed?")
    if changes:
        for item in changes:
            st.write("✅ " + item)
    else:
        st.write("No automatic changes were made.")

    st.markdown("### Suggestions to check")
    for item in suggestions:
        st.write("💡 " + item)

    st.markdown("### Download your revised document")
    txt_col, docx_col = st.columns(2)
    with txt_col:
        st.download_button(
            "Download revised TXT",
            data=edited,
            file_name="revised_document.txt",
            mime="text/plain",
            key=f"{result_key}_txt"
        )
    with docx_col:
        st.download_button(
            "Download revised DOCX",
            data=create_docx(edited),
            file_name="revised_document.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            key=f"{result_key}_docx"
        )

st.divider()
demo_tab, upload_tab = st.tabs(["🚀 Try the live demo", "📄 Upload a document"])

with demo_tab:
    st.subheader("Try a sample legal document")
    st.write(
        "This sample contains a few intentional spelling and wording mistakes "
        "so you can see what the prototype can detect."
    )
    demo_text = st.text_area(
        "Sample document (you can change this text)",
        value=SAMPLE_TEXT,
        height=220,
        key="demo_input"
    )
    if st.button("Review Sample Document", type="primary"):
        revised, changes, suggestions = review_document(demo_text)
        st.session_state["demo_result"] = (
            demo_text, revised, changes, suggestions
        )

    if "demo_result" in st.session_state:
        original, revised, changes, suggestions = st.session_state["demo_result"]
        show_results(
            original, revised, changes, suggestions, "demo"
        )

with upload_tab:
    st.subheader("Upload your own document")
    uploaded_file = st.file_uploader(
        "Choose a PDF, DOCX, or TXT file",
        type=["pdf", "docx", "txt"],
        key="document_upload"
    )

    if uploaded_file is not None:
        st.success(f"Uploaded: {uploaded_file.name}")
        if uploaded_file.size > 10 * 1024 * 1024:
            st.error("Please upload a document smaller than 10 MB.")
        elif st.button("Review Uploaded Document", type="primary"):
            try:
                original = extract_text(uploaded_file)
                if not original.strip():
                    st.error(
                        "No readable text was found. Scanned PDFs may need "
                        "text recognition first."
                    )
                else:
                    revised, changes, suggestions = review_document(original)
                    st.session_state["upload_result"] = (
                        original, revised, changes, suggestions
                    )
            except Exception as error:
                st.error(f"Could not read this document: {error}")

    if "upload_result" in st.session_state:
        original, revised, changes, suggestions = st.session_state["upload_result"]
        show_results(
            original, revised, changes, suggestions, "upload"
        )

st.divider()
with st.expander("How the prototype works"):
    st.write("1. Choose the live demo or upload a PDF, DOCX, or TXT document.")
    st.write("2. Python extracts the document's text.")
    st.write("3. Programmed rules check for selected spelling, wording, and spacing issues.")
    st.write("4. The app displays the original text, revised text, a change count, and suggestions.")
    st.write("5. You can edit the revised text and download it as TXT or DOCX.")

with st.expander("Limitations and privacy"):
    st.write(
        "This version uses programmed text-processing rules. It is not a "
        "trained AI or machine-learning legal model, and it does not understand "
        "the law or verify whether a contract is accurate or enforceable."
    )
    st.write(
        "It may miss mistakes or suggest wording that does not fit the context. "
        "A person must review every change. Do not upload private or confidential "
        "legal documents to this classroom demonstration."
    )
    st.write(
        "This code does not intentionally save or send uploaded documents "
        "to an external service."
    )

st.caption("AI Legal Document Assistant | Educational Prototype")
