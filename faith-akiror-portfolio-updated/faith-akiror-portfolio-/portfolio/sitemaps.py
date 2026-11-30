from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Project, PublishStatus


class StaticViewSitemap(Sitemap):
    priority = 1.0
    changefreq = 'weekly'

    def items(self):
        return ['portfolio:home']

    def location(self, item):
        return reverse(item)


class ProjectSitemap(Sitemap):
    priority = 0.8
    changefreq = 'weekly'

    def items(self):
        return Project.objects.filter(status=PublishStatus.PUBLISHED, is_visible=True)

    def lastmod(self, obj):
        return obj.updated_at
