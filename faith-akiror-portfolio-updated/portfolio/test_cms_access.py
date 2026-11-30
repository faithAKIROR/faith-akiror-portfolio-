"""CMS login, logout, protected dashboard and public-site integration tests."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

from portfolio.models import HeroSection, Project


ADMIN_LOGIN = '/studio-admin/login/'
ADMIN_HOME = '/studio-admin/'
TEST_PASSWORD = 'correct-horse-battery-staple-42'


@pytest.fixture
def seeded(db):
    call_command('seed_portfolio')


@pytest.fixture
def admin_user(db):
    return get_user_model().objects.create_superuser(
        username='faith-test', email='faith@example.com', password=TEST_PASSWORD
    )


def test_admin_dashboard_redirects_anonymous_users_to_login(client, seeded):
    response = client.get(ADMIN_HOME)
    assert response.status_code == 302
    assert ADMIN_LOGIN in response['Location']


def test_login_page_renders(client, seeded):
    response = client.get(ADMIN_LOGIN)
    assert response.status_code == 200
    assert b'name="username"' in response.content
    assert b'name="password"' in response.content


def test_wrong_password_is_rejected(client, admin_user):
    response = client.post(ADMIN_LOGIN, {'username': 'faith-test', 'password': 'wrong'})
    assert response.status_code == 200  # form re-rendered with an error
    assert b'errornote' in response.content
    assert client.get(ADMIN_HOME).status_code == 302


def test_login_opens_dashboard_and_logout_closes_it(client, admin_user, seeded):
    response = client.post(ADMIN_LOGIN, {'username': 'faith-test', 'password': TEST_PASSWORD})
    assert response.status_code == 302  # redirect after successful login

    dashboard = client.get(ADMIN_HOME)
    assert dashboard.status_code == 200
    assert b'Content Management Dashboard' in dashboard.content

    logout = client.post(reverse('admin:logout'))
    assert logout.status_code == 200  # Django shows the "logged out" page
    assert client.get(ADMIN_HOME).status_code == 302


def test_non_staff_user_cannot_enter_admin(client, db):
    get_user_model().objects.create_user(username='plain', password=TEST_PASSWORD)
    client.post(ADMIN_LOGIN, {'username': 'plain', 'password': TEST_PASSWORD})
    assert client.get(ADMIN_HOME).status_code == 302


def test_admin_hero_edit_appears_on_public_site(client, admin_user, seeded):
    client.force_login(admin_user)
    hero = HeroSection.objects.filter(is_active=True).first()
    change_url = reverse('admin:portfolio_herosection_change', args=[hero.pk])

    response = client.post(change_url, {
        'greeting': 'Hello, I am a CMS test.',
        'headline': 'Edited through the CMS',
        'introduction': hero.introduction,
        'is_active': 'on',
        'portrait_alt': hero.portrait_alt,
        'animation_type': hero.animation_type,
        'animation_speed_ms': hero.animation_speed_ms,
        'animation_pause_ms': hero.animation_pause_ms,
        'primary_button_text': hero.primary_button_text,
        'primary_button_link': hero.primary_button_link,
        'secondary_button_text': hero.secondary_button_text,
        'show_primary_button': 'on',
        'show_secondary_button': 'on',
        'show_social_links': 'on',
        'enable_background_animation': 'on',
        '_save': 'Save',
    })
    assert response.status_code == 302

    hero.refresh_from_db()
    assert hero.headline == 'Edited through the CMS'

    public = client.get('/')
    assert public.status_code == 200
    assert b'Hello, I am a CMS test.' in public.content
    assert b'Edited through the CMS' in public.content


def test_all_five_existing_projects_are_kept_and_public(client, seeded):
    names = set(Project.objects.values_list('slug', flat=True))
    assert names == {
        'league-os',
        'manya',
        'faith-creative-studio',
        'roots-foundation-uganda',
        'python-calculator-app',
    }
    public = client.get('/')
    assert public.status_code == 200
    for slug in names:
        assert client.get(f'/projects/{slug}/').status_code == 200
