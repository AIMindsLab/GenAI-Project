# GenAI PDF Question Generator

A FastAPI web application that uploads a PDF, uses OpenAI and Pinecone to analyze the document, generates 10 text-based questions and answers, and returns the result as a downloadable PDF.

## Features

- Upload PDF documents through a simple browser interface
- Validate uploaded files before processing
- Extract text from PDFs with LangChain
- Split document text into question and answer contexts
- Store document chunks in a Pinecone vector index
- Generate 10 questions with a Chat Completions model
- Review and refine the generated questions
- Retrieve relevant document context and generate answers
- Display and download the generated questions and answers as a PDF
- Serve uploaded and generated PDFs through FastAPI

## Tech Stack

- **Backend:** FastAPI and Uvicorn
- **Frontend:** HTML, CSS, and JavaScript
- **PDF processing:** PyPDFLoader and ReportLab
- **AI orchestration:** LangChain
- **Language model:** OpenAI Chat Completions
- **Embeddings:** OpenAI `text-embedding-3-small`
- **Vector database:** Pinecone Serverless
- **Configuration:** python-dotenv

## System Diagram

```mermaid
flowchart LR
    User[User] --> UI[Browser UI<br/>static/index.html]
    UI -->|Upload PDF| API[FastAPI Server<br/>api.py]
    API -->|Validate and save| Storage[(static/docs)]

    API -->|Generate questions| Helper[LangChain Workflow<br/>helper/helper.py]
    Helper -->|Extract PDF text| PDF[PyPDFLoader]
    PDF -->|Document text| Split[Token Text Splitters]

    Split -->|Text chunks| Embed[OpenAI Embeddings<br/>text-embedding-3-small]
    Embed -->|Vectors| Pinecone[(Pinecone Vector Index<br/>question-answer)]

    Split -->|Question context| Chat[OpenAI Chat Model]
    Chat -->|Initial questions| Refine[Question Refinement]
    Refine -->|10 final questions| Retrieval[Similarity Search]
    Pinecone --> Retrieval
    Retrieval -->|Relevant context| Answer[Answer Generation]
    Chat --> Answer

    Answer --> PDFOut[ReportLab PDF Generator]
    PDFOut -->|Questions and answers PDF| Storage
    Storage -->|PDF download| UI
```

## Project Structure

```text
GenAI-Project/
|-- api.py                 # FastAPI application and API routes
|-- helper/
|   `-- helper.py          # PDF loading, generation, and Pinecone logic
|-- static/
|   |-- index.html         # Web upload and download interface
|   `-- docs/              # Uploaded and generated PDF files
|-- requirements.txt       # Python dependencies
|-- .env                   # API keys (keep private)
`-- README.md
```

## Prerequisites

- Python 3.10 or newer
- An OpenAI API key
- A Pinecone API key
- Internet access for OpenAI and Pinecone

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/AIMindsLab/GenAI-Project.git
cd GenAI-Project
```

### 2. Create and activate a virtual environment

#### Option A: Conda

```powershell
conda create -n genai-project python=3.12 -y
conda activate genai-project
```

To deactivate the environment when finished:

```powershell
conda deactivate
```

#### Option B: Python venv

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create or update `.env` in the project root:

```dotenv
OPENAI_API_KEY=your_openai_api_key
PINECONE_API_KEY=your_pinecone_api_key
```

Do not commit real API keys. Add `.env` to `.gitignore` if it is not already excluded.

## Running the Application

Start the FastAPI server:

```powershell
python api.py
```

Or use Uvicorn directly:

```powershell
python -m uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000> in a browser.

Interactive API documentation is available at:

- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>

## How to Use

1. Open the application in a browser.
2. Select a PDF file.
3. Click **Upload PDF**.
4. Confirm the uploaded PDF link.
5. Click **Generate Question**.
6. Wait while the document is processed, analyzed, and indexed.
7. Open or download the generated questions-and-answers PDF.

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | Serves the web interface |
| `POST` | `/upload` | Uploads a PDF file |
| `POST` | `/generate-questions` | Generates questions and answers for an uploaded PDF |
| `GET` | `/download/{filename}` | Downloads a generated or uploaded PDF |
| `GET` | `/static/{path}` | Serves static files and PDFs |

### Generate Questions Example

After a successful upload, send the returned URL:

```json
{
  "url": "/static/docs/document.pdf"
}
```

Request:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/generate-questions" `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"url":"/static/docs/document.pdf"}'
```

## Generation Workflow

1. The PDF is loaded and split into pages.
2. The document text is divided into question-generation and answer-context chunks.
3. An OpenAI embedding model converts answer chunks into vectors.
4. The chunks are stored in the `question-answer` Pinecone index.
5. OpenAI generates 10 questions and a second pass refines them.
6. Similar document chunks are retrieved for each question.
7. OpenAI generates an answer from the retrieved context.
8. ReportLab creates a PDF containing the question-answer pairs.

## Pinecone Behavior

The application deletes and recreates the Pinecone index named `question-answer` for every generation request. The index uses:

- **Dimension:** `1536`
- **Metric:** `cosine`
- **Cloud:** AWS
- **Region:** `us-east-1`

Use a dedicated Pinecone project and account resources, as document processing recreates shared index data.

## OpenAI Configuration

The chat model is configured in `helper/helper.py`:

```python
chat_model = ChatOpenAI(
    model="gpt-6.3-astra"
)
```

Replace `gpt-6.3-astra` with an OpenAI model name that is enabled for your account, for example a model available through your current OpenAI API configuration. The embeddings model is `text-embedding-3-small`.

## Notes and Limitations

- Only PDF uploads are accepted.
- Uploaded PDFs replace previously uploaded PDF files in `static/docs`.
- Generated questions and answers depend on the quality and extractable text of the source PDF.
- Scanned PDFs require OCR before text extraction.
- A new Pinecone index is recreated for each generation request.
- The project does not currently provide automated tests or persistent document history.
- Processing may take longer for large documents and is subject to OpenAI and Pinecone quotas.