import pymupdf
import re


def extract_text_from_pdf(pdf_path):
    """
    Extract text from every page of a PDF.
    Preserve the original page number.
    """

    extracted_pages = []

    pdf_document = pymupdf.open(pdf_path)

    for page_number, page in enumerate(pdf_document, start=1):
        page_text = page.get_text("text")

        if page_text.strip():
            extracted_pages.append({
                "page": page_number,
                "text": page_text
            })

    pdf_document.close()

    return extracted_pages


def clean_text(text):
    """
    Remove unnecessary spaces and line breaks.
    """

    text = re.sub(r"\s+", " ", text)
    return text.strip()


def create_chunks(extracted_pages, document_name, chunk_size=700, overlap=100):
    """
    Divide extracted page text into smaller chunks.
    Keep document name and page number.
    """

    chunks = []
    chunk_id = 1

    for page_data in extracted_pages:

        text = clean_text(page_data["text"])

        start = 0

        while start < len(text):

            end = start + chunk_size
            chunk_text = text[start:end]

            if chunk_text.strip():
                chunks.append({
                    "chunk_id": chunk_id,
                    "document": document_name,
                    "page": page_data["page"],
                    "text": chunk_text
                })

                chunk_id += 1

            if end >= len(text):
                break

            start = end - overlap

    return chunks


def process_pdf(pdf_path, document_name):
    """
    Complete PDF processing function.
    """

    extracted_pages = extract_text_from_pdf(pdf_path)

    chunks = create_chunks(
        extracted_pages,
        document_name
    )

    return chunks