from django.urls import path

from . import api, site_api, views

app_name = 'portfolio'

urlpatterns = [
    path('', views.home, name='home'),
    path('projects/<slug:slug>/', views.project_detail, name='project_detail'),
    path('cv/download/', views.cv_download, name='cv_download'),
    path('robots.txt', views.robots_txt, name='robots_txt'),
    # REST API endpoints
    path('api/v1/site/', site_api.site_content, name='api_site_content'),
    path('api/v1/projects/', api.ProjectListAPIView.as_view(), name='api_project_list'),
    path('api/v1/projects/<slug:slug>/', api.ProjectDetailAPIView.as_view(), name='api_project_detail'),
    path('api/v1/contact/', api.ContactSubmitAPIView.as_view(), name='api_contact_submit'),
]
