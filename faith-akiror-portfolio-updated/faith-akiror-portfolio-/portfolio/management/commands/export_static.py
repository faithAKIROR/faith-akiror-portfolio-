import os
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.test import Client

from portfolio.models import Project, PublishStatus


class Command(BaseCommand):
    help = 'Export static HTML mirror of portfolio pages for instant web preview compatibility.'

    def handle(self, *args, **options):
        client = Client()
        base_dir = Path(settings.BASE_DIR)

        # 1. Export Homepage
        resp = client.get('/', HTTP_HOST='127.0.0.1:8000')
        if resp.status_code == 200:
            html = resp.content.decode('utf-8')
            # Normalize static links for root
            html = re.sub(r'href="/static/', 'href="static/', html)
            html = re.sub(r'src="/static/', 'src="static/', html)
            # Normalize project links to relative path
            html = re.sub(r'href="/projects/([a-zA-Z0-9_\-]+)/"', r'href="projects/\1/"', html)
            (base_dir / 'index.html').write_text(html, encoding='utf-8')
            self.stdout.write(self.style.SUCCESS('Exported root index.html'))
        else:
            self.stdout.write(self.style.ERROR(f'Failed to render homepage: {resp.status_code}'))

        # 2. Export Project Detail Pages
        projects = Project.objects.filter(status=PublishStatus.PUBLISHED, is_visible=True)
        for proj in projects:
            p_dir = base_dir / 'projects' / proj.slug
            p_dir.mkdir(parents=True, exist_ok=True)
            p_resp = client.get(f'/projects/{proj.slug}/', HTTP_HOST='127.0.0.1:8000')
            if p_resp.status_code == 200:
                p_html = p_resp.content.decode('utf-8')
                # Adjust asset paths from 2 levels deep
                p_html = re.sub(r'href="/static/', 'href="../../static/', p_html)
                p_html = re.sub(r'src="/static/', 'src="../../static/', p_html)
                p_html = re.sub(r'href="static/', 'href="../../static/', p_html)
                p_html = re.sub(r'src="static/', 'src="../../static/', p_html)
                p_html = re.sub(r'href="/projects/([a-zA-Z0-9_\-]+)/"', r'href="../\1/"', p_html)
                p_html = re.sub(r'href="/#', 'href="../../#', p_html)
                p_html = re.sub(r'href="/"', 'href="../../"', p_html)
                (p_dir / 'index.html').write_text(p_html, encoding='utf-8')
                self.stdout.write(self.style.SUCCESS(f'Exported projects/{proj.slug}/index.html'))

        self.stdout.write(self.style.SUCCESS('Static export completed successfully.'))
