"""
modules/ocr.py
File validation, PDF text extraction (PyMuPDF), and optional OCR (OpenCV + Tesseract).
Never fabricates text when a scanned image cannot be read by OCR.
"""

import os
import shutil

ALLOWED_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg'}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB

# Optional dependency detection
try:
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    try:
        import fitz as pymupdf
        HAS_PYMUPDF = True
    except ImportError:
        pymupdf = None
        HAS_PYMUPDF = False

try:
    import cv2
    import numpy as np
    HAS_OPENCV = True
except ImportError:
    cv2 = None
    np = None
    HAS_OPENCV = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    Image = None
    HAS_PIL = False

try:
    import pytesseract
    # Check common Windows install path if not on PATH
    tesseract_cmd = shutil.which('tesseract')
    if not tesseract_cmd:
        for candidate in [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        ]:
            if os.path.exists(candidate):
                pytesseract.pytesseract.tesseract_cmd = candidate
                tesseract_cmd = candidate
                break
    HAS_TESSERACT = bool(tesseract_cmd)
except ImportError:
    pytesseract = None
    HAS_TESSERACT = False


def get_capabilities():
    """Return runtime extraction/OCR capability status."""
    return {
        'pymupdf': HAS_PYMUPDF,
        'opencv': HAS_OPENCV,
        'pillow': HAS_PIL,
        'tesseract_ocr': HAS_TESSERACT,
        'llm_api_configured': bool(os.getenv('OPENAI_API_KEY') or os.getenv('GEMINI_API_KEY')),
        'allowed_extensions': sorted(ALLOWED_EXTENSIONS),
        'max_file_size_mb': MAX_FILE_SIZE_BYTES // (1024 * 1024),
    }


def validate_uploaded_file(file_storage, max_bytes=MAX_FILE_SIZE_BYTES):
    """
    Validate file presence, extension, magic bytes, and size.
    Returns (is_valid: bool, error_message: str | None, file_ext: str).
    """
    if file_storage is None or not getattr(file_storage, 'filename', ''):
        return False, 'No file selected. Please upload a PDF, JPG, or PNG lab report.', ''

    filename = file_storage.filename.strip()
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return (
            False,
            f'Unsupported file type "{ext or "unknown"}". Accepted formats: PDF, JPG, JPEG, PNG.',
            ext,
        )

    stream = file_storage.stream
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)

    if size == 0:
        return False, 'The uploaded file is empty. Please upload a readable medical report.', ext
    if size > max_bytes:
        limit_mb = max_bytes / (1024 * 1024)
        return False, f'File exceeds the {limit_mb:.0f} MB safety limit.', ext

    header = stream.read(16)
    stream.seek(0)

    # Basic magic-byte validation to prevent disguised executable uploads
    if ext == '.pdf' and not header.startswith(b'%PDF'):
        return False, 'The uploaded PDF file appears corrupted or invalid (missing PDF header).', ext
    if ext == '.png' and not header.startswith(b'\x89PNG\r\n\x1a\n'):
        return False, 'The uploaded PNG file appears corrupted or invalid.', ext
    if ext in ('.jpg', '.jpeg') and not header.startswith(b'\xff\xd8\xff'):
        return False, 'The uploaded JPEG file appears corrupted or invalid.', ext

    return True, None, ext


def _preprocess_image_for_ocr(image_path):
    """Apply grayscale, denoising, contrast enhancement, and adaptive thresholding when OpenCV is available."""
    if not HAS_OPENCV:
        if HAS_PIL:
            return Image.open(image_path)
        return None

    img = cv2.imread(image_path)
    if img is None:
        return None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Denoise lightly while preserving sharp digits/decimal points
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    # Mild contrast normalization (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)
    # Adaptive thresholding for uneven phone-camera lighting
    thresh = cv2.adaptiveThreshold(
        enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
    )
    return thresh


def _ocr_image_object(img_obj):
    if not HAS_TESSERACT or img_obj is None:
        return ''
    custom_config = r'--oem 3 --psm 6'
    return pytesseract.image_to_string(img_obj, config=custom_config) or ''


def extract_text_from_file(file_path):
    """
    Extract text with page numbers from a PDF or image file.
    Returns dict:
        {
            'success': bool,
            'pages': [{'page': int, 'text': str, 'method': str}],
            'raw_text': str,
            'page_count': int,
            'extraction_method': str,
            'ocr_status': str,
            'warnings': [str],
        }
    """
    ext = os.path.splitext(file_path)[1].lower()
    pages = []
    warnings = []
    ocr_status = 'not_needed'
    method_used = 'none'

    if ext == '.pdf':
        if not HAS_PYMUPDF:
            return {
                'success': False,
                'pages': [],
                'raw_text': '',
                'page_count': 0,
                'extraction_method': 'unavailable',
                'ocr_status': 'pymupdf_missing',
                'warnings': ['PyMuPDF is not installed. Run: pip install pymupdf'],
            }

        try:
            doc = pymupdf.open(file_path)
        except Exception as exc:
            return {
                'success': False,
                'pages': [],
                'raw_text': '',
                'page_count': 0,
                'extraction_method': 'error',
                'ocr_status': 'unreadable',
                'warnings': [f'Could not open PDF file: {exc}'],
            }

        page_count = len(doc)
        if page_count == 0:
            doc.close()
            return {
                'success': False,
                'pages': [],
                'raw_text': '',
                'page_count': 0,
                'extraction_method': 'empty',
                'ocr_status': 'unreadable',
                'warnings': ['PDF contains zero pages.'],
            }

        ocr_used = False
        digital_used = False
        scanned_pages_without_ocr = []

        for idx, page in enumerate(doc, start=1):
            text = (page.get_text('text') or '').strip()
            if len(text) >= 25:
                digital_used = True
                pages.append({'page': idx, 'text': text, 'method': 'PyMuPDF digital text'})
            else:
                # Likely a scanned PDF page -> attempt OCR if available
                if HAS_TESSERACT and (HAS_OPENCV or HAS_PIL):
                    try:
                        pix = page.get_pixmap(dpi=250)
                        if HAS_OPENCV:
                            arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                            if pix.n == 4:
                                arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2GRAY)
                            elif pix.n == 3:
                                arr = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
                            ocr_text = _ocr_image_object(arr).strip()
                        else:
                            from io import BytesIO
                            img = Image.open(BytesIO(pix.tobytes('png')))
                            ocr_text = _ocr_image_object(img).strip()
                        ocr_used = True
                        pages.append({'page': idx, 'text': ocr_text, 'method': 'Tesseract OCR (scanned PDF)'})
                    except Exception as exc:
                        warnings.append(f'OCR failed on page {idx}: {exc}')
                        pages.append({'page': idx, 'text': text, 'method': 'OCR failed'})
                else:
                    scanned_pages_without_ocr.append(idx)
                    pages.append({'page': idx, 'text': text, 'method': 'Scanned page (OCR engine unavailable)'})

        doc.close()

        if digital_used and ocr_used:
            method_used = 'PyMuPDF + Tesseract OCR'
            ocr_status = 'hybrid_success'
        elif digital_used:
            method_used = 'PyMuPDF digital text'
            ocr_status = 'not_needed'
        elif ocr_used:
            method_used = 'Tesseract OCR'
            ocr_status = 'ocr_success'
        else:
            method_used = 'PyMuPDF (no embedded text)'
            ocr_status = 'ocr_unavailable'

        if scanned_pages_without_ocr:
            warnings.append(
                f'Page(s) {", ".join(map(str, scanned_pages_without_ocr))} appear to be scanned images, '
                'but Tesseract OCR is not installed on this system. Install Tesseract-OCR and pytesseract/pillow '
                'for automatic scanned image extraction, or manually enter the test values in the verification table.'
            )

    elif ext in ('.png', '.jpg', '.jpeg'):
        page_count = 1
        if HAS_TESSERACT and (HAS_OPENCV or HAS_PIL):
            try:
                preprocessed = _preprocess_image_for_ocr(file_path)
                ocr_text = _ocr_image_object(preprocessed).strip()
                method_used = 'OpenCV + Tesseract OCR' if HAS_OPENCV else 'Pillow + Tesseract OCR'
                ocr_status = 'ocr_success' if ocr_text else 'ocr_empty'
                pages.append({'page': 1, 'text': ocr_text, 'method': method_used})
                if not ocr_text:
                    warnings.append(
                        'Image was processed with OCR, but no readable text could be extracted. '
                        'Please ensure the report photo is sharp, well-lit, and uncropped.'
                    )
            except Exception as exc:
                ocr_status = 'ocr_error'
                method_used = 'OCR failed'
                warnings.append(f'Image OCR failed: {exc}')
                pages.append({'page': 1, 'text': '', 'method': method_used})
        else:
            ocr_status = 'ocr_unavailable'
            method_used = 'Image uploaded (OCR engine not installed)'
            warnings.append(
                'Image file validated and saved securely, but Tesseract OCR is not installed on this computer. '
                'Digital PDF reports extract automatically with PyMuPDF. You can also add/verify test rows manually below.'
            )
            pages.append({'page': 1, 'text': '', 'method': method_used})
    else:
        return {
            'success': False,
            'pages': [],
            'raw_text': '',
            'page_count': 0,
            'extraction_method': 'unsupported',
            'ocr_status': 'unsupported',
            'warnings': [f'Unsupported extension: {ext}'],
        }

    raw_text = '\n\n'.join(
        f"--- Page {p['page']} ({p['method']}) ---\n{p['text']}" for p in pages if p['text']
    ).strip()

    return {
        'success': True,
        'pages': pages,
        'raw_text': raw_text,
        'page_count': page_count,
        'extraction_method': method_used,
        'ocr_status': ocr_status,
        'warnings': warnings,
    }
