from rest_framework import serializers

from .models import Project, ProjectCategory, ProjectMedia


class ProjectCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectCategory
        fields = ('id', 'name', 'slug', 'description')


class ProjectMediaSerializer(serializers.ModelSerializer):
    media_type_display = serializers.CharField(source='get_media_type_display', read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProjectMedia
        fields = ('id', 'title', 'caption', 'media_type', 'media_type_display', 'image_url', 'order')

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None


class ProjectSerializer(serializers.ModelSerializer):
    primary_category = ProjectCategorySerializer(read_only=True)
    categories = ProjectCategorySerializer(many=True, read_only=True)
    category_slugs = serializers.ListField(source='all_category_slugs', read_only=True)
    technologies_list = serializers.ListField(read_only=True)
    status_display = serializers.CharField(source='get_project_status_display', read_only=True)
    cover_image_url = serializers.SerializerMethodField()
    detail_url = serializers.SerializerMethodField()
    media_items = ProjectMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = (
            'id',
            'name',
            'slug',
            'short_description',
            'detailed_description',
            'primary_category',
            'categories',
            'category_slugs',
            'technologies_list',
            'project_status',
            'status_display',
            'cover_image_url',
            'cover_alt',
            'github_url',
            'live_demo_url',
            'figma_url',
            'is_design_showcase',
            'device_frame',
            'problem_statement',
            'design_process',
            'design_solution',
            'case_study',
            'is_featured',
            'detail_url',
            'media_items',
        )

    def get_cover_image_url(self, obj):
        if obj.cover_image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.cover_image.url) if request else obj.cover_image.url
        return None

    def get_detail_url(self, obj):
        return obj.get_absolute_url()
