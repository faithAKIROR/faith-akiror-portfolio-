from django.db import migrations, models

import portfolio.validators

# Old palette defaults -> new palette. Only rows that still hold an OLD default
# are changed. Colours the owner has customised in the CMS are left untouched.
OLD_TO_NEW = {
    'primary_color': {'#C86D51': '#7EFC9F'},
    'accent_color': {'#3D5A58': '#236871'},
    'dark_surface_color': {'#0E1116': '#081F26'},
    'light_surface_color': {'#F7F5F0': '#FAFAFA'},
}


def refresh_palette_values(apps, schema_editor):
    SiteSettings = apps.get_model('portfolio', 'SiteSettings')
    for row in SiteSettings.objects.all():
        changed = []
        for field, mapping in OLD_TO_NEW.items():
            current = (getattr(row, field) or '').upper()
            if current in mapping:
                setattr(row, field, mapping[current])
                changed.append(field)
        if changed:
            row.save(update_fields=changed)


class Migration(migrations.Migration):

    dependencies = [
        ('portfolio', '0002_correct_name_spelling'),
    ]

    operations = [
        migrations.AlterField(
            model_name='sitesettings',
            name='primary_color',
            field=models.CharField(
                default='#7EFC9F',
                help_text='Primary accent colour (hex, e.g. #7EFC9F). Used for buttons, active nav and icons.',
                max_length=7,
                validators=[portfolio.validators.validate_hex_color],
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='accent_color',
            field=models.CharField(
                default='#236871',
                help_text='Secondary colour (hex, e.g. #236871). Used for teal sections and category elements.',
                max_length=7,
                validators=[portfolio.validators.validate_hex_color],
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='dark_surface_color',
            field=models.CharField(
                default='#081F26',
                help_text='Dark surface colour (hex, e.g. #081F26). Used for the hero, nav, footer and dark sections.',
                max_length=7,
                validators=[portfolio.validators.validate_hex_color],
            ),
        ),
        migrations.AlterField(
            model_name='sitesettings',
            name='light_surface_color',
            field=models.CharField(
                default='#FAFAFA',
                help_text='Light surface colour (hex, e.g. #FAFAFA). Used for About, Education, Skills and cards.',
                max_length=7,
                validators=[portfolio.validators.validate_hex_color],
            ),
        ),
        migrations.RunPython(refresh_palette_values, migrations.RunPython.noop),
    ]
