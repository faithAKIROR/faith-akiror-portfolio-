import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.test import Client

from portfolio.models import Project, PublishStatus

LOCAL_ORIGIN = 'http://127.0.0.1:8000'
# Django puts a per-render CSRF token in every form. It is useless in a static copy, so it is removed.
CSRF_INPUT = re.compile(r'<input type="hidden" name="csrfmiddlewaretoken" value="[^"]*">\n?')


def _rewrite(html, rules):
    for pattern, replacement in rules:
        html = re.sub(pattern, replacement, html)
    return html


class Command(BaseCommand):
    help = 'Rebuild the static HTML copies (index.html and projects/<slug>/index.html) from the live templates and CMS data.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--site-url',
            default=settings.SITE_URL,
            help='Public address of the live site, e.g. https://example.onrender.com. Used for absolute share-image links.',
        )

    def handle(self, *args, **options):
        base_dir = Path(settings.BASE_DIR)
        site_url = (options['site_url'] or '').rstrip('/')
        client = Client()

        # Homepage: static links are relative to the site root.
        resp = client.get('/', HTTP_HOST='127.0.0.1:8000')
        if resp.status_code != 200:
            self.stdout.write(self.style.ERROR(f'Failed to render homepage: {resp.status_code}'))
            return
        html = _rewrite(resp.content.decode('utf-8'), [
            (r'(href|src)="/static/', r'\1="static/'),
            (r'href="/projects/([a-zA-Z0-9_\-]+)/"', r'href="projects/\1/"'),
        ])
        self._write(base_dir / 'index.html', html, site_url)
        self.stdout.write(self.style.SUCCESS('Exported root index.html'))

        # Project case studies: one folder per published project, assets two levels up.
        projects = Project.objects.filter(status=PublishStatus.PUBLISHED, is_visible=True)
        for proj in projects:
            resp = client.get(f'/projects/{proj.slug}/', HTTP_HOST='127.0.0.1:8000')
            if resp.status_code != 200:
                self.stdout.write(self.style.ERROR(f'Failed to render projects/{proj.slug}: {resp.status_code}'))
                continue
            p_html = _rewrite(resp.content.decode('utf-8'), [
                (r'(href|src)="/static/', r'\1="../../static/'),
                (r'(href|src)="static/', r'\1="../../static/'),
                (r'href="/projects/([a-zA-Z0-9_\-]+)/"', r'href="../\1/"'),
                (r'href="/#', r'href="../../#'),
                (r'href="/"', r'href="../../"'),
            ])
            p_dir = base_dir / 'projects' / proj.slug
            p_dir.mkdir(parents=True, exist_ok=True)
            self._write(p_dir / 'index.html', p_html, site_url)
            self.stdout.write(self.style.SUCCESS(f'Exported projects/{proj.slug}/index.html'))

        self.stdout.write(self.style.SUCCESS('Static export completed successfully.'))

    def _write(self, path, html, site_url):
        html = CSRF_INPUT.sub('', html)
        if site_url:
            html = html.replace(LOCAL_ORIGIN, site_url)
        path.write_text(html, encoding='utf-8')
