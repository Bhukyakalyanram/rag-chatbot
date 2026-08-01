"""Extract raw text from supported source formats."""
import io
import re

from app.models.document import SourceType


def clean_text(text: str) -> str:
    """Collapse excessive whitespace left over from PDF/HTML extraction."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(file_bytes: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return clean_text("\n\n".join(pages))


def extract_docx(file_bytes: bytes) -> str:
    import docx
    document = docx.Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    return clean_text("\n\n".join(paragraphs))


def extract_markdown_or_faq(file_bytes: bytes) -> str:
    # Stored as plain text; Markdown syntax is fine to keep — chunking
    # treats it as text. FAQs are expected in a similar plain/markdown format.
    return clean_text(file_bytes.decode("utf-8", errors="ignore"))


def extract_web(html_bytes: bytes) -> str:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_bytes, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return clean_text(soup.get_text(separator="\n"))


_EXTRACTORS = {
    SourceType.pdf: extract_pdf,
    SourceType.docx: extract_docx,
    SourceType.markdown: extract_markdown_or_faq,
    SourceType.faq: extract_markdown_or_faq,
    SourceType.web: extract_web,
}


def extract_text(file_bytes: bytes, source_type: SourceType) -> str:
    extractor = _EXTRACTORS.get(source_type)
    if extractor is None:
        raise ValueError(f"No extractor registered for source_type={source_type}")
    return extractor(file_bytes)
