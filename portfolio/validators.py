import os
import re

from django.core.exceptions import ValidationError

HEX_COLOR_RE = re.compile(r'^#[0-9A-Fa-f]{6}$')
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_IMAGE_BYTES = 8 * 1024 * 1024


def validate_hex_color(value: str) -> None:
    if not HEX_COLOR_RE.match(value or ''):
        raise ValidationError('Enter a valid 6-digit hex color code (e.g. #7EFC9F).')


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


# ---------------------------------------------------------------------------
# Logo / SVG handling
# ---------------------------------------------------------------------------

LOGO_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.svg'}
MAX_SVG_BYTES = 1024 * 1024  # 1 MB is far more than any logo needs

SVG_NS = 'http://www.w3.org/2000/svg'
# Only drawing elements are kept. Anything else (script, foreignObject, iframe,
# image, use, style, animate, set, ...) is removed together with its children.
SVG_ALLOWED_TAGS = {
    'svg', 'g', 'path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon',
    'defs', 'lineargradient', 'radialgradient', 'stop', 'clippath', 'mask', 'title', 'desc',
    'text', 'tspan',
}
SVG_ALLOWED_ATTRS = {
    'id', 'class', 'd', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry',
    'width', 'height', 'points', 'transform', 'fill', 'fill-rule', 'fill-opacity',
    'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'stroke-opacity',
    'stroke-dasharray', 'opacity', 'viewbox', 'preserveaspectratio', 'clip-path', 'mask',
    'offset', 'stop-color', 'stop-opacity', 'gradientunits', 'gradienttransform',
    'clippathunits', 'maskunits', 'font-family', 'font-size', 'font-weight',
    'text-anchor', 'dominant-baseline', 'letter-spacing', 'version', 'xmlns', 'role',
}
SVG_URL_RE = re.compile(r'url\(\s*[\'"]?\s*(?!#)', re.IGNORECASE)


def _local_name(tag: str) -> str:
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def sanitize_svg_bytes(data: bytes) -> bytes:
    """Return a cleaned SVG document, or raise ValidationError.

    Rejects DOCTYPE/ENTITY declarations (entity expansion and external
    references), then keeps only an allowlist of drawing elements and
    attributes. Scripts, event handlers, javascript: and external URLs are
    dropped.
    """
    import xml.etree.ElementTree as ET

    if len(data) > MAX_SVG_BYTES:
        raise ValidationError('SVG file size must not exceed 1 MB.')
    upper = data.upper()
    if b'<!DOCTYPE' in upper or b'<!ENTITY' in upper:
        raise ValidationError('SVG files with DOCTYPE or ENTITY declarations are not allowed.')

    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValidationError('The SVG file is not valid XML.') from exc
    if _local_name(root.tag) != 'svg':
        raise ValidationError('The file does not contain an SVG root element.')

    def clean(element, parent_allowed=True):
        for child in list(element):
            name = _local_name(child.tag).lower()
            if name not in SVG_ALLOWED_TAGS:
                element.remove(child)
                continue
            for attr in list(child.attrib):
                local = _local_name(attr).lower()
                value = child.attrib[attr]
                if (
                    local.startswith('on')
                    or local not in SVG_ALLOWED_ATTRS
                    or 'javascript:' in value.replace(' ', '').lower()
                    or SVG_URL_RE.search(value)
                    or 'data:' in value.lower()
                ):
                    del child.attrib[attr]
            clean(child)

    for attr in list(root.attrib):
        local = _local_name(attr).lower()
        if local.startswith('on') or local not in SVG_ALLOWED_ATTRS:
            del root.attrib[attr]
    clean(root)

    ET.register_namespace('', SVG_NS)
    return ET.tostring(root, encoding='utf-8', xml_declaration=False)


def validate_logo_file(uploaded_file) -> None:
    """Logo uploads: PNG, JPEG, WebP or SVG within the image size limit."""
    if not uploaded_file:
        return
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in LOGO_EXTENSIONS:
        raise ValidationError('Logo must be a PNG, JPG, WebP, or SVG file.')
    if uploaded_file.size == 0:
        raise ValidationError('The logo file cannot be empty.')
    if uploaded_file.size > MAX_IMAGE_BYTES:
        raise ValidationError('Logo file size must not exceed 8 MB.')
    if ext == '.svg':
        uploaded_file.seek(0)
        sanitize_svg_bytes(uploaded_file.read())
        uploaded_file.seek(0)
