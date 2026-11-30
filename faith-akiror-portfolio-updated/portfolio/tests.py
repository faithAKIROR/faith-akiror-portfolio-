import tempfile
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from portfolio.models import (
    AnimatedTitle,
    ContactMessage,
    CVDocument,
    Experience,
    PageSection,
    Project,
    ProjectCategory,
    PublishStatus,
    SiteSettings,
    SocialLink,
)
from portfolio.validators import validate_hex_color, validate_pdf_file


@pytest.fixture(autouse=True)
def clear_cache_between_tests():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def seeded_db(db):
    from django.core.management import call_command
    call_command('seed_portfolio')


@pytest.fixture
def temp_media_root(settings):
    with tempfile.TemporaryDirectory() as tmpdir:
        with override_settings(MEDIA_ROOT=Path(tmpdir)):
            yield Path(tmpdir)


# ---------------------------------------------------------------------------
# Model & Validator Tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_export_static_management_command(seeded_db):
    from django.core.management import call_command
    call_command('export_static')
    assert Path('index.html').exists()
    assert 'Faith Akilor' in Path('index.html').read_text()


@pytest.mark.django_db
def test_validators_reject_invalid_inputs():
    with pytest.raises(ValidationError):
        validate_hex_color('not-a-color')

    validate_hex_color('#C86D51')

    bad_ext = SimpleUploadedFile('resume.txt', b'%PDF-1.4 content', content_type='text/plain')
    with pytest.raises(ValidationError):
        validate_pdf_file(bad_ext)

    empty_pdf = SimpleUploadedFile('empty.pdf', b'', content_type='application/pdf')
    with pytest.raises(ValidationError):
        validate_pdf_file(empty_pdf)

    fake_pdf = SimpleUploadedFile('fake.pdf', b'MZ_NOT_A_PDF', content_type='application/pdf')
    with pytest.raises(ValidationError):
        validate_pdf_file(fake_pdf)

    real_pdf = SimpleUploadedFile('cv.pdf', b'%PDF-1.4\n%Valid PDF bytes\n', content_type='application/pdf')
    validate_pdf_file(real_pdf)


@pytest.mark.django_db
def test_social_link_is_ready_requires_visible_and_url():
    hidden = SocialLink.objects.create(platform='github', label='GitHub', url='https://github.com/example', is_visible=False)
    blank = SocialLink.objects.create(platform='linkedin', label='LinkedIn', url='', is_visible=True)
    ready = SocialLink.objects.create(platform='x', label='X', url='https://x.com/example', is_visible=True)

    assert hidden.is_ready is False
    assert blank.is_ready is False
    assert ready.is_ready is True


@pytest.mark.django_db
def test_cv_document_filename_normalization():
    cv = CVDocument.objects.create(title='Faith CV', download_filename='Faith_Akilor_CV')
    cv.full_clean()
    assert cv.download_filename == 'Faith_Akilor_CV.pdf'
    assert cv.is_available is False


# ---------------------------------------------------------------------------
# Public Views, CMS Reactivity & API Tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_homepage_renders_seeded_content(client, seeded_db):
    resp = client.get(reverse('portfolio:home'))
    assert resp.status_code == 200
    html = resp.content.decode()
    assert 'Hello, I’m Faith Akilor.' in html
    assert 'League OS' in html
    assert 'MANYA' in html
    assert 'ROOTS Foundation Uganda' in html
    assert 'Faith Creative Studio' in html
    assert 'Python Calculator App' in html
    assert 'Asakawalo Enterprises' in html
    assert 'Makerere University Business School' in html


@pytest.mark.django_db
def test_cms_changes_reflect_immediately_without_code_changes(client, seeded_db):
    cat = ProjectCategory.objects.first()
    Project.objects.create(
        name='Dynamic CMS Project',
        slug='dynamic-cms-project',
        short_description='Added directly through CMS.',
        detailed_description='Full description from database.',
        primary_category=cat,
        status=PublishStatus.PUBLISHED,
        is_visible=True,
    )
    AnimatedTitle.objects.create(title='Django Architect', order=10, is_visible=True)

    resp = client.get(reverse('portfolio:home'))
    html = resp.content.decode()
    assert 'Dynamic CMS Project' in html
    assert 'Django Architect' in html

    # Disabling a section hides it from the homepage
    PageSection.objects.filter(key=PageSection.SectionKey.SKILLS).update(is_visible=False)
    resp_after = client.get(reverse('portfolio:home'))
    assert 'id="skills"' not in resp_after.content.decode()


@pytest.mark.django_db
def test_draft_project_hidden_from_public_but_previewable_by_staff(client, seeded_db):
    cat = ProjectCategory.objects.first()
    draft = Project.objects.create(
        name='Secret Draft Project',
        slug='secret-draft-project',
        short_description='Not published yet.',
        detailed_description='Draft details.',
        primary_category=cat,
        status=PublishStatus.DRAFT,
        is_visible=True,
    )

    home_html = client.get(reverse('portfolio:home')).content.decode()
    assert 'Secret Draft Project' not in home_html

    detail_resp = client.get(draft.get_absolute_url())
    assert detail_resp.status_code == 404

    # Anonymous user cannot use ?preview=1
    anon_preview = client.get(f'{draft.get_absolute_url()}?preview=1')
    assert anon_preview.status_code == 404

    # Staff user can preview
    User = get_user_model()
    staff = User.objects.create_user(username='faith', password='StrongPassword123!', is_staff=True)
    client.force_login(staff)
    staff_preview = client.get(f'{draft.get_absolute_url()}?preview=1')
    assert staff_preview.status_code == 200
    assert 'Secret Draft Project' in staff_preview.content.decode()


@pytest.mark.django_db
def test_project_category_filtering_view_and_api(client, seeded_db):
    resp = client.get(reverse('portfolio:home'), {'category': 'mobile-app-design'})
    assert resp.status_code == 200
    assert 'League OS' in resp.content.decode()

    api_resp = client.get(reverse('portfolio:api_project_list'), {'category': 'web-app-design'})
    assert api_resp.status_code == 200
    slugs = [item['slug'] for item in api_resp.json()]
    assert 'league-os' in slugs
    assert 'manya' in slugs

    detail_api = client.get(reverse('portfolio:api_project_detail', kwargs={'slug': 'league-os'}))
    assert detail_api.status_code == 200
    assert detail_api.json()['name'] == 'League OS'


@pytest.mark.django_db
def test_seo_sitemap_and_robots_and_protected_admin(client, seeded_db, settings):
    sitemap_resp = client.get('/sitemap.xml')
    assert sitemap_resp.status_code == 200
    assert 'league-os' in sitemap_resp.content.decode()

    robots_resp = client.get(reverse('portfolio:robots_txt'))
    assert robots_resp.status_code == 200
    assert f'Disallow: /{settings.ADMIN_URL}' in robots_resp.content.decode()

    admin_resp = client.get(f'/{settings.ADMIN_URL}')
    assert admin_resp.status_code == 302
    assert 'login' in admin_resp['Location']


# ---------------------------------------------------------------------------
# CV Download Endpoint Tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_cv_download_unavailable_shows_helpful_message(client, seeded_db):
    resp = client.get(reverse('portfolio:cv_download'))
    assert resp.status_code == 404
    html = resp.content.decode()
    assert 'CV PDF is currently unavailable' in html


@pytest.mark.django_db
def test_cv_download_serves_real_pdf_and_supports_replacement(client, seeded_db, temp_media_root):
    pdf_v1 = SimpleUploadedFile('faith_v1.pdf', b'%PDF-1.4\nVersion 1 CV\n%%EOF', content_type='application/pdf')
    cv_doc = CVDocument.objects.first()
    cv_doc.cv_file = pdf_v1
    cv_doc.download_filename = 'Faith_Akilor_CV.pdf'
    cv_doc.save()

    resp = client.get(reverse('portfolio:cv_download'))
    assert resp.status_code == 200
    assert resp['Content-Type'] == 'application/pdf'
    assert 'Faith_Akilor_CV.pdf' in resp['Content-Disposition']
    assert resp['X-Content-Type-Options'] == 'nosniff'
    body = b''.join(resp.streaming_content)
    assert body == b'%PDF-1.4\nVersion 1 CV\n%%EOF'

    # Replace CV and verify updated PDF is served immediately
    pdf_v2 = SimpleUploadedFile('faith_v2.pdf', b'%PDF-1.4\nVersion 2 Updated CV\n%%EOF', content_type='application/pdf')
    cv_doc.cv_file = pdf_v2
    cv_doc.save()

    resp2 = client.get(reverse('portfolio:cv_download'))
    assert resp2.status_code == 200
    assert b''.join(resp2.streaming_content) == b'%PDF-1.4\nVersion 2 Updated CV\n%%EOF'


# ---------------------------------------------------------------------------
# Contact Form & Spam Protection Tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_contact_form_valid_submission_saves_and_sends_email(client, seeded_db):
    SiteSettings.objects.update(contact_recipient_email='faith@example.com')

    resp = client.post(
        reverse('portfolio:home'),
        data={
            'name': 'Alex Recruiter',
            'email': 'alex@example.org',
            'subject': 'Senior Full-Stack Role',
            'message': 'Hello Faith, we would love to discuss an engineering opportunity with you.',
            'website': '',
        },
        HTTP_X_REQUESTED_WITH='XMLHttpRequest',
    )
    assert resp.status_code == 201
    assert resp.json()['ok'] is True
    assert ContactMessage.objects.count() == 1
    saved = ContactMessage.objects.first()
    assert saved.email_sent is True
    assert len(mail.outbox) == 1
    assert 'Senior Full-Stack Role' in mail.outbox[0].subject
    assert mail.outbox[0].to == ['faith@example.com']


@pytest.mark.django_db
def test_contact_form_rejects_honeypot_and_invalid_input(client, seeded_db):
    # Honeypot filled
    spam_resp = client.post(
        reverse('portfolio:home'),
        data={
            'name': 'Bot User',
            'email': 'bot@example.com',
            'subject': 'Buy cheap stuff',
            'message': 'Spam message exceeding ten chars.',
            'website': 'https://spam.example.com',
        },
        HTTP_X_REQUESTED_WITH='XMLHttpRequest',
    )
    assert spam_resp.status_code == 400
    assert ContactMessage.objects.count() == 0
    assert len(mail.outbox) == 0

    # Header injection / CRLF attempt in subject
    bad_resp = client.post(
        reverse('portfolio:api_contact_submit'),
        data={
            'name': 'Valid Name',
            'email': 'valid@example.com',
            'subject': 'Hello\r\nBcc: evil@example.com',
            'message': 'This is a valid length message.',
        },
        content_type='application/json',
    )
    assert bad_resp.status_code == 400
    assert ContactMessage.objects.count() == 0


@pytest.mark.django_db
def test_contact_form_rate_limiting(client, seeded_db):
    payload = {
        'name': 'Visitor',
        'email': 'visitor@example.com',
        'subject': 'Project Question',
        'message': 'Checking rate limiting protection on the contact endpoint.',
        'website': '',
    }
    for _ in range(5):
        r = client.post(reverse('portfolio:home'), data=payload, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        assert r.status_code == 201

    blocked = client.post(reverse('portfolio:home'), data=payload, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    assert blocked.status_code == 429
    assert ContactMessage.objects.count() == 5


@pytest.mark.django_db
def test_contact_form_failed_delivery_is_not_reported_as_success(client, seeded_db):
    from unittest.mock import patch

    payload = {
        'name': 'Delivery Test',
        'email': 'delivery@example.com',
        'subject': 'Delivery failure check',
        'message': 'This message should report an error when the mail server refuses it.',
        'website': '',
    }
    with patch('portfolio.services.EmailMessage.send', side_effect=OSError('Brevo rejected the recipient')):
        resp = client.post(reverse('portfolio:home'), data=payload, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        api_resp = client.post(reverse('portfolio:api_contact_submit'), data=payload, content_type='application/json')

    assert resp.status_code == 502
    assert resp.json()['ok'] is False
    assert 'could not be sent' in resp.json()['message']
    assert api_resp.status_code == 502
    assert api_resp.json()['ok'] is False
    saved = ContactMessage.objects.order_by('id').first()
    assert saved.email_sent is False
    assert 'Brevo rejected' in saved.email_error


@pytest.mark.django_db
def test_contact_form_successful_ajax_response_is_ok(client, seeded_db):
    resp = client.post(
        reverse('portfolio:home'),
        data={
            'name': 'Good Delivery',
            'email': 'good@example.com',
            'subject': 'Delivery success check',
            'message': 'This message should be accepted by the mail backend.',
            'website': '',
        },
        HTTP_X_REQUESTED_WITH='XMLHttpRequest',
    )
    assert resp.status_code == 201
    assert resp.json()['ok'] is True
    assert resp.json()['message'] == SiteSettings.objects.first().contact_success_message


@pytest.mark.django_db
def test_contact_success_uses_cms_message(client, seeded_db):
    SiteSettings.objects.update(contact_success_message='Thanks, I will reply within two days.')
    resp = client.post(
        reverse('portfolio:home'),
        data={
            'name': 'CMS Message',
            'email': 'cms@example.com',
            'subject': 'CMS message check',
            'message': 'This submission should return the CMS success message.',
            'website': '',
        },
        HTTP_X_REQUESTED_WITH='XMLHttpRequest',
    )
    assert resp.status_code == 201
    assert resp.json()['message'] == 'Thanks, I will reply within two days.'
