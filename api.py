from pathlib import Path
from uuid import uuid4
from urllib.parse import unquote, urlparse
import asyncio

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
import uvicorn

from helper.helper import load_pdf

doc_folder="docs"
STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR = STATIC_DIR / doc_folder
DOCS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class GenerateQuestionRequest(BaseModel):
    url: str


def clear_pdf_files() -> None:
    for pdf_file in DOCS_DIR.rglob("*"):
        if pdf_file.is_file() and pdf_file.suffix.lower() == ".pdf":
            pdf_file.unlink()


def generate_question_answer_pdf(
    questions: list[str],
    answers: list[str],
    output_filename: str | None = None,
) -> Path:
    """Generate a PDF containing each question followed by its answer."""
    if len(questions) != len(answers):
        raise ValueError("Questions and answers must contain the same number of items.")

    safe_filename = Path(output_filename).name if output_filename else f"qa_{uuid4().hex}.pdf"
    if not safe_filename.lower().endswith(".pdf"):
        safe_filename += ".pdf"

    output_path = DOCS_DIR / safe_filename
    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title="Questions and Answers",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "QaTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        spaceAfter=20,
    )
    content: list = [Paragraph("Questions and Answers", title_style), Spacer(1, 8)]

    for index, (question, answer) in enumerate(zip(questions, answers), start=1):
        question_text = str(question).replace("\n", "<br/>")
        answer_text = str(answer).replace("\n", "<br/>")
        content.extend(
            [
                Paragraph(f"<b>Question {index}</b>", styles["Heading3"]),
                Paragraph(question_text, styles["BodyText"]),
                Spacer(1, 6),
                Paragraph("<b>Answer</b>", styles["Heading4"]),
                Paragraph(answer_text, styles["BodyText"]),
                Spacer(1, 12),
            ]
        )

    document.build(content)
    return output_path


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/download/{filename}")
async def download_pdf(filename: str) -> FileResponse:
    safe_filename = Path(filename).name
    pdf_path = (DOCS_DIR / safe_filename).resolve()

    if DOCS_DIR.resolve() not in pdf_path.parents:
        raise HTTPException(status_code=400, detail="Invalid PDF filename.")
    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=404, detail="PDF file was not found.")

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=safe_filename,
        headers={"Content-Disposition": f'inline; filename="{safe_filename}"'},
    )


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    content = await file.read()
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="The selected file is not a valid PDF.")

    safe_name = Path(file.filename).name
    destination = DOCS_DIR / safe_name
    clear_pdf_files()
    destination.write_bytes(content)

    return {
        "filename": safe_name,
        "url": f"/static/{doc_folder}/{safe_name}",
        "download_url": f"/download/{safe_name}",
    }


@app.post("/generate-questions")
async def generate_questions(request: GenerateQuestionRequest) -> dict:
    parsed_url = urlparse(request.url)
    requested_path = unquote(parsed_url.path)

    expected_prefix = f"/static/{doc_folder}/"
    if not requested_path.startswith(expected_prefix):
        raise HTTPException(status_code=400, detail="A valid uploaded PDF URL is required.")

    filename = Path(requested_path[len(expected_prefix):]).name
    pdf_path = (DOCS_DIR / filename).resolve()

    if DOCS_DIR.resolve() not in pdf_path.parents:
        raise HTTPException(status_code=400, detail="Invalid PDF URL.")
    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=404, detail="Uploaded PDF was not found.")

    try:
        questions, answers = await asyncio.to_thread(load_pdf, str(pdf_path))
        output_path = generate_question_answer_pdf(
            questions=questions,
            answers=answers,
            output_filename=f"questions_{uuid4().hex}.pdf",
        )
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to generate questions: {error}",
        ) from error

    return {
        "filename": output_path.name,
        "url": f"/static/{doc_folder}/{output_path.name}",
        "download_url": f"/download/{output_path.name}",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
