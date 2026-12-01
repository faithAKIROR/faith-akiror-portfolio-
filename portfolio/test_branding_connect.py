import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from portfolio.models import SiteSettings, SocialLink
from portfolio.validators import sanitize_svg_bytes

SAFE = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M0 0h10v10z" fill="#7EFC9F"/></svg>'


def test_sanitiser_keeps_plain_drawing():
    out = sanitize_svg_bytes(SAFE)
    assert b'<path' in out and b'M0 0h10v10z' in out


def test_sanitiser_strips_scripts_handlers_and_links():
    dirty = (
        b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)">'
        b'<script>alert(1)</script>'
        b'<foreignObject><iframe src="x"/></foreignObject>'
        b'<a href="javascript:alert(1)"/><rect width="5" height="5" onclick="x()"/>'
        b'<image href="https://evil.example/x.png"/>'
        b'<path d="M0 0" fill="url(https://evil.example/p)"/>'
        b'</svg>'
    )
    out = sanitize_svg_bytes(dirty).decode()
    for bad in ('script', 'foreignObject', 'iframe', 'javascript', 'onclick', 'onload', 'image', 'evil.example', '<a', 'xmlns="http://www.w3.org/2000/svg" xmlns'):
        assert bad not in out
    assert '<rect' in out and '<path' in out


@pytest.mark.parametrize('payload', [
    b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x "y">]><svg xmlns="http://www.w3.org/2000/svg"/>',
    b'<html><body>not svg</body></html>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><unclosed>',
])
def test_sanitiser_rejects_unsafe_or_broken_input(payload):
    with pytest.raises(ValidationError):
        sanitize_svg_bytes(payload)


@pytest.mark.django_db
def test_connect_section_is_before_footer_and_has_no_placeholder_text():
    SiteSettings.objects.create(full_name='Faith Akiror')
    SocialLink.objects.create(platform='github', label='GitHub', url='https://github.com/x', icon_name='github', is_visible=True)
    html = Client().get('/').content.decode()
    assert 'id="connect"' in html
    assert 'Use the contact form above' not in html
    assert html.index('id="connect"') < html.index('<footer class="site-footer">')
    assert 'target="_blank" rel="noopener noreferrer"' in html[html.index('connect__link'):]


@pytest.mark.django_db
def test_connect_section_hidden_when_no_links():
    SiteSettings.objects.create(full_name='Faith Akiror')
    html = Client().get('/').content.decode()
    assert 'id="connect"' not in html
    assert 'Use the contact form above' not in html


@pytest.mark.django_db
def test_social_icons_appear_only_in_connect_section():
    SiteSettings.objects.create(full_name='Faith Akiror')
    SocialLink.objects.create(platform='github', label='GitHub', url='https://github.com/x', icon_name='github', is_visible=True)
    html = Client().get('/').content.decode()
    assert 'hero__socials' not in html
    assert 'contact-socials' not in html
    assert html.count('class="connect__link"') == 1
