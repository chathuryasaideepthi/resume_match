from pathlib import Path
from io import BytesIO
from docx import Document
import pymupdf
import pytesseract
from zipfile import ZipFile,BadZipFile
from lxml import etree
from PIL import Image
import re
from app.services.resume_parser import extract_pdf_text

# TESSERACT CONFIGURATION


pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

# BULK PDF TEXT EXTRACTION WITH OCR

def extract_bulk_pdf_text(file_path: str) -> str:
    """
    Extract PDF text for bulk resume processing.

    1. Try normal PDF extraction.
    2. Detect unreadable custom-font encoding.
    3. Use OCR when normal extraction is empty or unreadable.
    """

    pdf_path = Path(file_path)
    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"Resume PDF not found: {file_path}"
        )

    # STEP 1: Normal PDF extraction
    extracted_text = extract_pdf_text(str(pdf_path))

    # Detect custom-font encoding such as /gid00029/
    has_custom_encoding = bool(
        re.search(r"/gid\d+", extracted_text or "")
    )

    if extracted_text and extracted_text.strip() and not has_custom_encoding:
        print(
            f"Normal PDF text extraction successful: "
            f"{pdf_path.name}"
        )
        return extracted_text.strip()
    if has_custom_encoding:
        print(
            f"Custom font encoding detected. "
            f"Trying OCR: {pdf_path.name}"
        )
    else:
        print(
            f"No selectable text found. "
            f"Trying OCR: {pdf_path.name}"
        )

    # STEP 2: OCR fallback
    ocr_text = []
    document = pymupdf.open(str(pdf_path))

    try:
        for page_number, page in enumerate(document, start=1):
            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(2, 2),
                alpha=False
            )
            image = Image.open(
                BytesIO(pix.tobytes("png"))
            ).convert("RGB")
            page_text = pytesseract.image_to_string(
                image,
                lang="eng"
            )
            if page_text.strip():
                ocr_text.append(page_text.strip())
            print(
                f"OCR completed for page "
                f"{page_number}/{len(document)}"
            )

    finally:
        document.close()

    # STEP 3: Validate OCR result
    final_text = "\n".join(ocr_text).strip()

    if final_text:
        print(
            f"OCR extraction successful: "
            f"{pdf_path.name} | "
            f"Characters: {len(final_text)}"
        )
        return final_text

    # Preserve normal extraction as a last resort.
    if extracted_text and extracted_text.strip():
        print(
            f"OCR returned no text. "
            f"Using original PDF extraction: {pdf_path.name}"
        )
        return extracted_text.strip()

    raise ValueError(
        "No readable text found in resume, even after OCR"
    )

def extract_bulk_docx_text(file_path: str) -> str:
    try:
        document = Document(file_path)
    except BadZipFile:
        print(
            "Corrupted DOCX media detected. "
            "Trying XML text extraction..."
        )
        extracted_text = extract_docx_xml_text(file_path)
        if not extracted_text.strip():
            raise ValueError(
                "No readable text found in corrupted DOCX resume"
            )
        print(
            f"DOCX XML fallback successful: "
            f"{Path(file_path).name} | "
            f"Characters: {len(extracted_text)}"
        )
        return extracted_text.strip()
    extracted_text = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            extracted_text.append(paragraph.text)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    extracted_text.append(cell.text)
    image_text = extract_bulk_docx_image_text(file_path)
    if image_text.strip():
        extracted_text.append(image_text)
    final_text = "\n".join(extracted_text).strip()

    if len(final_text) < 100:
        xml_text = extract_docx_xml_text(file_path)

        if len(xml_text) > len(final_text):
            final_text = xml_text.strip()

    if not final_text:
        raise ValueError("No readable text found in DOCX resume")

    print(
        f"DOCX extraction successful: "
        f"{Path(file_path).name} | "
        f"Characters: {len(final_text)}"
    )

    return final_text

def extract_bulk_docx_image_text(file_path: str) -> str:
    """
    Extract text from embedded DOCX images.
    Skip corrupted images without stopping document extraction.
    """

    document = Document(file_path)
    extracted_text = []
    for image_number, shape in enumerate(
        document.inline_shapes, start=1
    ):
        try:
            image_rel_id = (
                shape._inline.graphic.graphicData
                .pic.blipFill.blip.embed
            )

            image_part = document.part.related_parts[image_rel_id]
            image = Image.open(
                BytesIO(image_part.blob)
            ).convert("RGB")

            image_text = pytesseract.image_to_string(
                image,
                lang="eng"
            ).strip()

            if image_text:
                extracted_text.append(image_text)
        except Exception as error:
            print(
                f"Skipping corrupted DOCX image "
                f"{image_number}: {error}"
            )
            continue
        print(
            f"DOCX image OCR completed: "
            f"{image_number}/{len(document.inline_shapes)}"
        )
    return "\n".join(extracted_text).strip()

def extract_docx_xml_text(file_path: str) -> str:
    """
    Extract all text nodes directly from DOCX XML.
    Handles Word documents whose text is missed by python-docx.
    """

    with ZipFile(file_path, "r") as docx_zip:
        document_xml = docx_zip.read("word/document.xml")
    root = etree.fromstring(document_xml)

    namespace = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    }

    text_nodes = root.xpath(".//w:t", namespaces=namespace)

    return "\n".join(
        node.text for node in text_nodes if node.text and node.text.strip()
    )