import pytest

from portfolio.site_api import _icon_slug


@pytest.mark.django_db
def test_site_api_returns_published_projects_in_featured_display_order(client, seeded_db):
    response = client.get('/api/v1/site/')

    assert response.status_code == 200
    assert response['Cache-Control'] == 'no-store'

    projects = response.json()['projects']
    slugs = [project['slug'] for project in projects]

    assert slugs[:3] == [
        'league-os',
        'manya',
        'roots-foundation-uganda',
    ]
    assert slugs[-2:] == [
        'faith-creative-studio',
        'python-calculator-app',
    ]


@pytest.mark.django_db
def test_site_api_returns_project_technology_items(client, seeded_db):
    response = client.get('/api/v1/site/')

    assert response.status_code == 200

    projects = response.json()['projects']
    league_os = next(project for project in projects if project['slug'] == 'league-os')

    assert league_os['technologies'] == [
        'Python', 'Django', 'Figma', 'Mobile UI/UX', 'JavaScript'
    ]
    assert league_os['technology_items'][0] == {
        'name': 'Python',
        'icon_slug': 'python',
        'icon_url': 'https://cdn.jsdelivr.net/npm/simple-icons@14/icons/python.svg',
    }
    assert league_os['detail_url'].endswith('/projects/league-os/')


@pytest.mark.django_db
def test_site_api_returns_experience_technology_items(client, seeded_db):
    response = client.get('/api/v1/site/')

    assert response.status_code == 200

    experiences = response.json()['work_experiences']
    freelance = next(
        item for item in experiences
        if item['job_title'] == 'Freelance Software Developer & Designer'
    )

    assert freelance['company'] == 'Faith Creative Studio'
    assert freelance['company_logo_url'] is None
    assert freelance['technology_items'][0]['name'] == 'Python'
    assert freelance['technology_items'][0]['icon_slug'] == 'python'


def test_technology_icon_slug_handles_special_characters():
    assert _icon_slug('Node.js') == 'nodedotjs'
    assert _icon_slug('C++') == 'cplusplus'
    assert _icon_slug('C#') == 'csharp'
