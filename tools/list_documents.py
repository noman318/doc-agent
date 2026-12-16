from pathlib import Path

from crewai.tools import BaseTool
from pydantic import BaseModel

INPUT_DIR = Path(__file__).resolve().parent.parent / "input_docs"
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv"}


class ListDocumentsInput(BaseModel):
    """No arguments needed."""


class ListDocumentsTool(BaseTool):
    name: str = "list_documents"
    description: str = (
        "Lists the documents available for analysis in the input_docs folder, "
        "with file type, size and (for PDFs) page count. Call this first, then "
        "read each file with read_document."
    )
    args_schema: type[BaseModel] = ListDocumentsInput

    def _run(self) -> str:
        if not INPUT_DIR.is_dir():
            return f"Input folder not found: {INPUT_DIR}"

        lines = []
        skipped = []
        for path in sorted(INPUT_DIR.iterdir()):
            if not path.is_file():
                continue
            ext = path.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                skipped.append(path.name)
                continue
            size_kb = path.stat().st_size / 1024
            info = f"- {path.name} ({ext[1:]}, {size_kb:.0f} KB"
            if ext == ".pdf":
                try:
                    from pypdf import PdfReader

                    info += f", {len(PdfReader(path).pages)} pages"
                except Exception as e:
                    info += f", unreadable: {e}"
            lines.append(info + ")")

        if not lines:
            return "No supported documents found in input_docs/."
        result = "Documents in input_docs/:\n" + "\n".join(lines)
        if skipped:
            result += "\nSkipped (unsupported type): " + ", ".join(skipped)
        return result
