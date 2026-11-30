import os
import re

from django.core.exceptions import ValidationError

HEX_COLOR_RE = re.compile(r'^#[0-9A-Fa-f]{6}$')
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def validate_hex_color(value: str) -> None:
    if not HEX_COLOR_RE.match(value or ''):
        raise ValidationError('Enter a valid 6-digit hex color code (e.g. #C86D51).')


def validate_pdf_file(uploaded_file) -> None:
    """Ensure uploaded documents are real, non-empty PDF files within size limits."""
    if not uploaded_file:
        return
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext != '.pdf':
        raise ValidationError('Only PDF files (.pdf) are allowed.')
    if uploaded_file.size == 0:
        raise ValidationError('The uploaded PDF file cannot be empty.')
    if uploaded_file.size > MAX_PDF_BYTES:
        raise ValidationError('PDF file size must not exceed 10 MB.')

    pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else None
    try:
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(0)
        header = uploaded_file.read(5)
    finally:
        if pos is not None and hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(pos)

    if header != b'%PDF-':
        raise ValidationError('Invalid PDF file header. Please upload a valid PDF document.')


def validate_image_size(uploaded_file) -> None:
    if uploaded_file and uploaded_file.size > MAX_IMAGE_BYTES:
        raise ValidationError('Image file size must not exceed 8 MB.')


def validate_favicon_file(uploaded_file) -> None:
    if not uploaded_file:
        return
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in {'.ico', '.png', '.svg', '.webp'}:
        raise ValidationError('Favicon must be .ico, .png, .svg, or .webp.')
    if uploaded_file.size > 2 * 1024 * 1024:
        raise ValidationError('Favicon file size must not exceed 2 MB.')
