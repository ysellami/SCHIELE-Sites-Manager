# Generated migration to populate new fields with existing data

from django.db import migrations


def populate_new_fields(apps, schema_editor):
    """
    Populate new fields with data from existing records
    """
    Site = apps.get_model('sites', 'Site')
    
    # Get all existing sites
    sites = Site.objects.all()
    
    for i, site in enumerate(sites, 1):
        # Generate unique code_station based on existing data or sequence
        if hasattr(site, 'code_site') and site.code_site:
            site.code_station = site.code_site
        else:
            # Generate a unique code based on region and sequence
            region_code = site.region[:3].upper() if site.region else 'STN'
            site.code_station = f"{region_code}-{i:03d}"
        
        # Copy capacity data
        if hasattr(site, 'capacite_lps') and site.capacite_lps:
            site.capacite_en_lps = site.capacite_lps
        else:
            site.capacite_en_lps = 1.0  # Default value
        
        # Set default values for required fields
        if not site.region:
            site.region = f"Région {i}"
        if not site.province:
            site.province = f"Province {i}"
        
        # Save the updated site
        site.save()


def reverse_populate_new_fields(apps, schema_editor):
    """
    Reverse operation - not needed for this migration
    """
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('sites', '0002_add_all_required_fields_step1'),
    ]

    operations = [
        migrations.RunPython(
            populate_new_fields,
            reverse_populate_new_fields,
        ),
    ]
