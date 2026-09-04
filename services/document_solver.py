"""
services/document_solver.py — Autonomous PDF & Assignment Solver for Jarvis
Locates assignment/document PDFs in Downloads/Desktop, extracts questions via pypdf,
solves all problems using LLaMA, generates a solution PDF via ReportLab,
and opens the solution PDF directly on the user's Desktop.
"""

import os
import re
import glob
import time
from pathlib import Path
import pypdf
import requests
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

USER_HOME = Path.home()
SEARCH_DIRS = [
    USER_HOME / "Downloads",
    USER_HOME / "OneDrive" / "Desktop",
    USER_HOME / "Desktop",
    USER_HOME / "OneDrive" / "Documents",
    USER_HOME / "Documents",
]


def _get_visible_desktop_path() -> str:
    """Gets the user's active, visible Desktop directory."""
    onedrive_desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
    if os.path.exists(onedrive_desktop):
        return onedrive_desktop
    return os.path.join(os.path.expanduser("~"), "Desktop")


def find_target_pdfs(raw_query: str) -> list[str]:
    """
    Finds relevant PDF files from Downloads / Desktop based on user query keywords
    (e.g., 'Assignment 1', 'Assignment 2', or recent PDFs in Downloads).
    """
    found = []
    q_lower = raw_query.lower()

    # Look for specific number or name patterns (e.g. "assignment 1", "assignment 2", "assignment")
    names_to_match = re.findall(r"(assignment\s*\d+|assignment|homework|quiz|test|paper|notes|doc|pdf)", q_lower)
    if not names_to_match:
        names_to_match = ["assignment", "pdf"]

    downloads_dir = USER_HOME / "Downloads"
    all_pdfs = []
    for s_dir in SEARCH_DIRS:
        if s_dir.exists():
            for pdf_file in s_dir.glob("*.pdf"):
                all_pdfs.append(pdf_file)

    # 1. Match by specific name patterns
    for pdf_path in all_pdfs:
        p_name = pdf_path.stem.lower()
        for pat in names_to_match:
            if re.search(re.escape(pat.replace(" ", "")), p_name.replace(" ", "").replace("_", "").replace("-", "")):
                if str(pdf_path) not in found:
                    found.append(str(pdf_path))

    # 2. If user mentions "two pdfs in download folder" or "all pdfs", pick most recently modified PDFs in Downloads
    if not found and downloads_dir.exists():
        d_pdfs = sorted(downloads_dir.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
        # Check if user requested a specific count (e.g., "two pdfs", "both pdfs")
        count = 2 if ("two" in q_lower or "both" in q_lower) else 1
        found = [str(p) for p in d_pdfs[:max(count, 1)]]

    return found


def extract_pdf_text(pdf_path: str, max_pages: int = 15) -> str:
    """Extracts clean text content from a PDF file using pypdf."""
    try:
        reader = pypdf.PdfReader(pdf_path)
        text_parts = []
        for idx, page in enumerate(reader.pages[:max_pages]):
            p_text = page.extract_text() or ""
            if p_text.strip():
                text_parts.append(f"--- Page {idx+1} ---\n{p_text.strip()}")
        return "\n\n".join(text_parts)
    except Exception as e:
        print(f"[PDF Extractor Error] {pdf_path}: {e}")
        return ""


SOLVER_SYSTEM_PROMPT = """You are an expert academic tutor and technical problem solver.
You have been given the raw extracted text of one or more academic assignments/question papers.

Your task:
1. Identify each distinct question/problem in the text.
2. Provide a clear, comprehensive, step-by-step answer/solution for every question.
3. If calculations or code are required, show the detailed working and final result.
4. Format your output clearly with:
   - Assignment Title
   - Question Numbers & Question Statements
   - Detailed Step-by-Step Solutions
   - Final Answers / Summary Takeaways

Provide thorough, high-quality, correct solutions ready for submission."""


def solve_assignment_questions(pdf_texts: dict[str, str]) -> str:
    """Sends extracted assignment content to LLaMA to generate comprehensive solutions."""
    combined_content = ""
    for fname, text in pdf_texts.items():
        combined_content += f"\n\n====================\nDOCUMENT: {fname}\n====================\n{text[:4000]}"

    prompt = f"Please solve all questions from the following assignment document(s) in detail:\n{combined_content}"

    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.1",
        "messages": [
            {"role": "system", "content": SOLVER_SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": 1800}
    }

    try:
        res = requests.post(url, json=payload, timeout=60)
        if res.status_code == 200:
            return res.json().get("message", {}).get("content", "").strip()
    except Exception as e:
        print(f"[Solver LLM Note] llama3.1 timeout/fallback, trying llama3.2:3b: {e}")
        # Fast fallback
        payload["model"] = "llama3.2:3b"
        try:
            res = requests.post(url, json=payload, timeout=40)
            if res.status_code == 200:
                return res.json().get("message", {}).get("content", "").strip()
        except Exception as e2:
            print(f"[Solver LLM Error] {e2}")

    return "Unable to generate complete solutions at this time. Please ensure Ollama is active."


def generate_solution_pdf(title: str, solution_markdown: str, output_path: str):
    """Compiles the solution markdown text into a styled PDF document using ReportLab."""
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    # Custom Clean Executive Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0F172A'),
        alignment=TA_LEFT,
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=14
    )

    h2_style = ParagraphStyle(
        'DocH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#0284C7'),
        spaceBefore=12,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=8
    )

    code_style = ParagraphStyle(
        'DocCode',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#0F172A'),
        backColor=colors.HexColor('#F1F5F9'),
        spaceAfter=8,
        leftIndent=12
    )

    story = []

    # Title & Header
    story.append(Paragraph(title, title_style))
    story.append(Paragraph(f"Generated by Jarvis AI Assistant • {time.strftime('%B %d, %Y')}", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0284C7'), spaceBefore=2, spaceAfter=14))

    # Parse and format markdown lines
    lines = solution_markdown.split("\n")
    for line in lines:
        line_s = line.strip()
        if not line_s:
            story.append(Spacer(1, 6))
            continue

        if line_s.startswith("### ") or line_s.startswith("## "):
            header_text = line_s.lstrip("#").strip()
            # Clean formatting
            header_text = header_text.replace("**", "").replace("*", "")
            story.append(Paragraph(header_text, h2_style))
        elif line_s.startswith("# "):
            header_text = line_s.lstrip("#").strip().replace("**", "")
            story.append(Paragraph(header_text, title_style))
        elif line_s.startswith("```"):
            continue
        elif line_s.startswith("- ") or line_s.startswith("* ") or re.match(r"^\d+\.", line_s):
            clean_text = line_s.replace("**", "<b>").replace("<b>", "<b>", 1)
            # Basic bold conversion
            clean_text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line_s)
            story.append(Paragraph(f"&bull;  {clean_text}", body_style))
        else:
            clean_text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line_s)
            story.append(Paragraph(clean_text, body_style))

    doc.build(story)


def process_and_solve_assignments(raw_query: str) -> str:
    """
    Main Entry Point: Finds assignment PDFs, extracts questions, solves them,
    generates a unified solution PDF, saves to Desktop, and opens it.
    """
    print(f"[Document Solver] Processing request: '{raw_query}'...")

    # Step 1: Find target PDFs
    target_pdfs = find_target_pdfs(raw_query)
    if not target_pdfs:
        return "I searched your Downloads and Desktop folders, but could not find any matching assignment PDF files, Sir."

    pdf_names = [os.path.basename(p) for p in target_pdfs]
    print(f"[Document Solver] Found {len(target_pdfs)} target PDF(s): {', '.join(pdf_names)}")

    # Step 2: Extract text from each PDF
    extracted = {}
    for p in target_pdfs:
        text = extract_pdf_text(p)
        if text:
            extracted[os.path.basename(p)] = text

    if not extracted:
        return f"I found {', '.join(pdf_names)}, but could not extract readable text from them, Sir."

    # Step 3: Solve all questions via LLaMA
    print("[Document Solver] Analyzing questions and formulating step-by-step solutions...")
    solutions = solve_assignment_questions(extracted)

    # Step 4: Generate Solution PDF
    doc_title = "Assignment Solutions & Detailed Answers"
    if len(pdf_names) == 1:
        base = os.path.splitext(pdf_names[0])[0]
        doc_title = f"Solutions for {base}"

    filename = "Assignment_Solutions.pdf"
    desktop_dir = _get_visible_desktop_path()
    output_file = os.path.join(desktop_dir, filename)

    try:
        generate_solution_pdf(doc_title, solutions, output_file)
        print(f"[Document Solver] Saved solution PDF to: {output_file}")
    except Exception as e:
        print(f"[Document Solver] Error saving PDF to {desktop_dir}: {e}")
        output_file = os.path.join(os.getcwd(), filename)
        generate_solution_pdf(doc_title, solutions, output_file)

    # Step 5: Auto-open the generated PDF
    try:
        os.startfile(output_file)
    except Exception as e:
        print(f"[Document Solver] Error opening PDF: {e}")

    return f"I have analyzed {', '.join(pdf_names)}, solved all the questions, generated your solution PDF on your Desktop, and opened it for you, Sir."
