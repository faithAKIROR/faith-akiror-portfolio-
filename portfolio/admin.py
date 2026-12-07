from django.contrib import admin, messages
from django.urls import reverse
from django.utils.html import format_html

from .models import (
    AboutHighlight,
    AboutSection,
    AnimatedTitle,
    ContactMessage,
    CVDocument,
    EducationCertification,
    Experience,
    HeroSection,
    NavigationItem,
    PageSection,
    Project,
    ProjectCategory,
    ProjectMedia,
    PublishStatus,
    SiteSettings,
    Skill,
    SkillCategory,
    SocialLink,
)

admin.site.site_header = 'Faith Akiror — Portfolio CMS'
admin.site.site_title = 'Faith Akiror CMS'
admin.site.index_title = 'Content Management Dashboard'


@admin.action(description='Publish selected items')
def make_published(modeladmin, request, queryset):
    updated = queryset.update(status=PublishStatus.PUBLISHED, is_visible=True)
    modeladmin.message_user(request, f'{updated} item(s) published.', messages.SUCCESS)


@admin.action(description='Move selected items to Draft')
def make_draft(modeladmin, request, queryset):
    updated = queryset.update(status=PublishStatus.DRAFT)
    modeladmin.message_user(request, f'{updated} item(s) moved to draft.', messages.INFO)


@admin.action(description='Show selected items on website')
def make_visible(modeladmin, request, queryset):
    updated = queryset.update(is_visible=True)
    modeladmin.message_user(request, f'{updated} item(s) set to visible.', messages.SUCCESS)


@admin.action(description='Hide selected items from website')
def make_hidden(modeladmin, request, queryset):
    updated = queryset.update(is_visible=False)
    modeladmin.message_user(request, f'{updated} item(s) hidden.', messages.INFO)


def _render_image_preview(image_field, label: str = 'Preview', height: int = 72) -> str:
    if not image_field:
        return format_html('<span style="color:#6b7280;font-size:12px;">No image uploaded</span>')
    return format_html(
        '<img src="{}" alt="{}" style="height:{}px;width:auto;border-radius:6px;'
        'border:1px solid #d1d5db;object-fit:cover;" />',
        image_field.url,
        label,
        height,
    )


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'professional_title', 'location', 'is_active', 'updated_at')
    readonly_fields = ('logo_preview', 'og_preview', 'updated_at')
    fieldsets = (
        ('Identity & Brand', {
            'fields': ('full_name', 'professional_title', 'location', 'brand_statement', 'monogram', 'is_active'),
        }),
        ('Logo & Favicon', {
            'fields': ('logo', 'logo_preview', 'favicon'),
        }),
        ('Brand Colors', {
            'fields': ('primary_color', 'accent_color', 'dark_surface_color', 'light_surface_color'),
        }),
        ('SEO & Open Graph', {
            'fields': ('meta_title', 'meta_description', 'og_image', 'og_preview'),
        }),
        ('Contact & Messaging', {
            'fields': (
                'contact_email',
                'whatsapp_number',
                'contact_recipient_email',
                'contact_form_enabled',
                'contact_success_message',
            ),
        }),
        ('Footer', {
            'fields': ('footer_tagline', 'footer_note', 'copyright_text', 'updated_at'),
        }),
    )

    @admin.display(description='Logo Preview')
    def logo_preview(self, obj):
        return _render_image_preview(obj.logo, 'Brand Logo', 56)

    @admin.display(description='OG Image Preview')
    def og_preview(self, obj):
        return _render_image_preview(obj.og_image, 'Open Graph Image', 80)


@admin.register(NavigationItem)
class NavigationItemAdmin(admin.ModelAdmin):
    list_display = ('label', 'href', 'order', 'is_visible', 'open_in_new_tab')
    list_editable = ('order', 'is_visible')
    search_fields = ('label', 'href')
    actions = [make_visible, make_hidden]


@admin.register(PageSection)
class PageSectionAdmin(admin.ModelAdmin):
    list_display = ('key', 'heading', 'order', 'is_visible', 'updated_at')
    list_editable = ('order', 'is_visible')
    list_filter = ('is_visible',)
    search_fields = ('key', 'heading', 'description')
    readonly_fields = ('section_image_preview', 'updated_at')
    actions = [make_visible, make_hidden]

    @admin.display(description='Section Image Preview')
    def section_image_preview(self, obj):
        return _render_image_preview(obj.section_image, obj.heading, 90)


@admin.register(HeroSection)
class HeroSectionAdmin(admin.ModelAdmin):
    list_display = ('greeting', 'animation_type', 'portrait_thumb', 'is_active', 'updated_at')
    readonly_fields = ('portrait_preview', 'background_preview', 'updated_at')
    fieldsets = (
        ('Hero Copy', {
            'fields': ('greeting', 'headline', 'introduction', 'is_active'),
        }),
        ('Portrait & Background', {
            'fields': ('portrait', 'portrait_preview', 'portrait_alt', 'background_image', 'background_preview'),
        }),
        ('Title Animation Settings', {
            'fields': ('animation_type', 'animation_speed_ms', 'animation_pause_ms', 'enable_background_animation'),
        }),
        ('Action Buttons & Social Links', {
            'fields': (
                'primary_button_text',
                'primary_button_link',
                'show_primary_button',
                'secondary_button_text',
                'show_secondary_button',
                'show_social_links',
                'updated_at',
            ),
        }),
    )

    @admin.display(description='Portrait')
    def portrait_thumb(self, obj):
        return _render_image_preview(obj.portrait, obj.portrait_alt, 44)

    @admin.display(description='Portrait Preview')
    def portrait_preview(self, obj):
        return _render_image_preview(obj.portrait, obj.portrait_alt, 140)

    @admin.display(description='Background Preview')
    def background_preview(self, obj):
        return _render_image_preview(obj.background_image, 'Hero Background', 100)


@admin.register(AnimatedTitle)
class AnimatedTitleAdmin(admin.ModelAdmin):
    list_display = ('title', 'order', 'is_visible')
    list_editable = ('order', 'is_visible')
    search_fields = ('title',)
    actions = [make_visible, make_hidden]


@admin.register(CVDocument)
class CVDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'download_filename', 'cv_status', 'is_visible', 'is_active', 'updated_at')
    list_editable = ('is_visible', 'is_active')
    readonly_fields = ('cv_status', 'updated_at')
    fieldsets = (
        ('CV PDF Upload', {
            'fields': ('title', 'cv_file', 'cv_status', 'download_filename'),
            'description': 'Upload or replace your real CV PDF here. Only valid PDF files are accepted.',
        }),
        ('Display & Availability', {
            'fields': ('button_label', 'unavailable_message', 'is_visible', 'is_active', 'updated_at'),
        }),
    )

    @admin.display(description='File Verification')
    def cv_status(self, obj):
        if obj.is_available:
            url = reverse('portfolio:cv_download')
            return format_html(
                '<span style="color:#15803d;font-weight:600;">Ready ({} KB)</span> · '
                '<a href="{}" target="_blank">Test Download</a>',
                max(1, obj.cv_file.size // 1024),
                url,
            )
        return format_html('<span style="color:#b45309;font-weight:600;">No PDF uploaded yet</span>')


@admin.register(AboutSection)
class AboutSectionAdmin(admin.ModelAdmin):
    list_display = ('heading', 'is_active', 'updated_at')
    readonly_fields = ('portrait_preview', 'updated_at')

    @admin.display(description='Portrait Preview')
    def portrait_preview(self, obj):
        return _render_image_preview(obj.portrait, obj.portrait_alt, 120)


@admin.register(AboutHighlight)
class AboutHighlightAdmin(admin.ModelAdmin):
    list_display = ('title', 'icon_name', 'order', 'is_visible')
    list_editable = ('order', 'is_visible')
    search_fields = ('title', 'description')
    actions = [make_visible, make_hidden]


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'company', 'track', 'date_range_display', 'order', 'status', 'is_visible')
    list_editable = ('order', 'status', 'is_visible')
    list_filter = ('track', 'employment_type', 'status', 'is_visible')
    search_fields = ('job_title', 'company', 'responsibilities', 'technologies')
    readonly_fields = ('logo_preview', 'updated_at')
    actions = [make_published, make_draft, make_visible, make_hidden]

    @admin.display(description='Company Logo Preview')
    def logo_preview(self, obj):
        return _render_image_preview(obj.company_logo, obj.company, 64)


class ProjectMediaInline(admin.TabularInline):
    model = ProjectMedia
    extra = 1
    fields = ('title', 'media_type', 'image', 'image_preview', 'caption', 'order', 'is_visible')
    readonly_fields = ('image_preview',)

    @admin.display(description='Preview')
    def image_preview(self, obj):
        return _render_image_preview(obj.image, obj.title, 54)


@admin.register(ProjectCategory)
class ProjectCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order', 'is_visible')
    list_editable = ('order', 'is_visible')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'primary_category',
        'project_status',
        'is_design_showcase',
        'is_featured',
        'display_order',
        'status',
        'is_visible',
        'preview_link',
    )
    list_editable = ('is_featured', 'display_order', 'status', 'is_visible')
    list_filter = ('primary_category', 'project_status', 'is_design_showcase', 'is_featured', 'status', 'is_visible')
    search_fields = ('name', 'short_description', 'detailed_description', 'technologies')
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('categories',)
    readonly_fields = ('cover_preview', 'created_at', 'updated_at')
    inlines = [ProjectMediaInline]
    actions = [make_published, make_draft, make_visible, make_hidden]

    fieldsets = (
        ('Core Project Details', {
            'fields': (
                'name',
                'slug',
                'primary_category',
                'categories',
                'project_status',
                'short_description',
                'detailed_description',
                'technologies',
            ),
        }),
        ('Visuals & Cover', {
            'fields': ('cover_image', 'cover_preview', 'cover_alt', 'device_frame'),
        }),
        ('UI/UX Case Study & Design Showcase', {
            'fields': (
                'is_design_showcase',
                'problem_statement',
                'design_process',
                'design_solution',
                'case_study',
            ),
        }),
        ('Links (Real URLs Only)', {
            'fields': ('github_url', 'live_demo_url', 'figma_url'),
        }),
        ('Publishing & Ordering', {
            'fields': ('is_featured', 'display_order', 'status', 'is_visible', 'created_at', 'updated_at'),
        }),
    )

    @admin.display(description='Cover Preview')
    def cover_preview(self, obj):
        return _render_image_preview(obj.cover_image, obj.name, 120)

    @admin.display(description='Preview')
    def preview_link(self, obj):
        if obj.pk:
            url = f'{obj.get_absolute_url()}?preview=1'
            return format_html('<a href="{}" target="_blank">Preview</a>', url)
        return '-'


class SkillInline(admin.TabularInline):
    model = Skill
    extra = 1
    fields = ('name', 'icon_name', 'description', 'order', 'is_visible')
    verbose_name = 'Skill'
    verbose_name_plural = (
        'Skills — deleting this category also deletes all skills listed here'
    )
    show_change_link = True


@admin.register(SkillCategory)
class SkillCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'skill_count', 'slug', 'order', 'is_visible')
    list_editable = ('order', 'is_visible')
    list_filter = ('is_visible',)
    search_fields = ('name', 'description', 'slug')
    ordering = ('order', 'name')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [SkillInline]
    actions = [make_visible, make_hidden]
    readonly_fields = ('deletion_warning',)

    @admin.display(description='Number of skills')
    def skill_count(self, obj):
        return obj.skills.count()

    @admin.display(description='Important deletion notice')
    def deletion_warning(self, obj):
        return format_html(
            '<strong>Warning:</strong> Deleting this category permanently '
            'deletes all skills assigned to it. To keep those skills, move '
            'them to another category before deleting this one.'
        )


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'icon_name', 'order', 'is_visible')
    list_editable = ('order', 'is_visible')
    list_filter = ('category', 'is_visible')
    search_fields = ('name', 'description', 'category__name')
    ordering = ('category__order', 'order', 'name')
    autocomplete_fields = ('category',)
    actions = [make_visible, make_hidden]


@admin.register(EducationCertification)
class EducationCertificationAdmin(admin.ModelAdmin):
    list_display = (
        'qualification',
        'institution',
        'entry_type',
        'completion_status',
        'date_label',
        'order',
        'status',
        'is_visible',
    )
    list_editable = ('order', 'status', 'is_visible')
    list_filter = ('entry_type', 'completion_status', 'status', 'is_visible')
    search_fields = ('qualification', 'institution', 'course', 'description')
    actions = [make_published, make_draft, make_visible, make_hidden]


@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ('label', 'platform', 'url', 'order', 'is_visible')
    list_editable = ('order', 'is_visible')
    list_filter = ('platform', 'is_visible')
    search_fields = ('label', 'url')
    actions = [make_visible, make_hidden]


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'is_read', 'email_sent', 'created_at')
    list_filter = ('is_read', 'email_sent', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('name', 'email', 'subject', 'message', 'ip_address', 'user_agent', 'email_sent', 'email_error', 'created_at')
    actions = ['mark_as_read']

    @admin.action(description='Mark selected inquiries as read')
    def mark_as_read(self, request, queryset):
        updated = queryset.update(is_read=True)
        self.message_user(request, f'{updated} inquiry(s) marked as read.', messages.SUCCESS)
