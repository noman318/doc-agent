from pathlib import Path

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

INPUT_DIR = Path(__file__).resolve().parent.parent / "input_docs"
MAX_CHARS = 40_000


class ReadDocumentInput(BaseModel):
    filename: str = Field(..., description="File name as shown by list_documents, e.g. 'report.pdf'.")
    start_page: int = Field(1, description="PDF only: first page to read (1-based).")
    end_page: int | None = Field(None, description="PDF only: last page to read (inclusive). Omit to read to the end.")


class ReadDocumentTool(BaseTool):
    name: str = "read_document"
    description: str = (
        "Extracts the text of one document from the input_docs folder. Supports "
        "PDF, DOCX, TXT, MD and CSV. PDF text is labelled by page number so "
        "claims can be cited. Long output is truncated; read the rest with "
        "start_page/end_page."
    )
    args_schema: type[BaseModel] = ReadDocumentInput

    def _run(self, filename: str, start_page: int = 1, end_page: int | None = None) -> str:
        path = (INPUT_DIR / filename).resolve()
        if path.parent != INPUT_DIR.resolve():
            return f"Refused: '{filename}' is not a file inside input_docs/."
        if not path.is_file():
            return f"File not found: '{filename}'. Call list_documents to see available files."

        ext = path.suffix.lower()
        try:
            if ext == ".pdf":
                text = self._read_pdf(path, start_page, end_page)
            elif ext == ".docx":
                text = self._read_docx(path)
            elif ext in {".txt", ".md", ".csv"}:
                text = path.read_text(encoding="utf-8", errors="replace")
            else:
                return f"Unsupported file type: {ext}"
        except Exception as e:
            return f"Failed to read '{filename}': {e}"

        if not text.strip():
            return f"No extractable text in '{filename}' (it may be scanned images)."
        if len(text) > MAX_CHARS:
            text = text[:MAX_CHARS] + (
                f"\n\n[TRUNCATED at {MAX_CHARS} characters. "
                "For PDFs, call again with a later start_page to read the rest.]"
            )
        return f"=== {filename} ===\n{text}"

    @staticmethod
    def _read_pdf(path: Path, start_page: int, end_page: int | None) -> str:
        from pypdf import PdfReader

        reader = PdfReader(path)
        total = len(reader.pages)
        start = max(start_page, 1)
        end = min(end_page or total, total)
        if start > total:
            return f"start_page {start} is beyond the last page ({total})."
        parts = [f"[{total} pages total; showing pages {start}-{end}]"]
        for number in range(start, end + 1):
            page_text = reader.pages[number - 1].extract_text() or ""
            parts.append(f"\n--- Page {number} ---\n{page_text.strip()}")
        return "\n".join(parts)

    @staticmethod
    def _read_docx(path: Path) -> str:
        from docx import Document

        doc = Document(path)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts)
