# Generated manually to clean up old models

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('analytics', '0001_initial'),
    ]

    operations = [
        # Supprimer les anciens modèles
        migrations.DeleteModel(
            name='ValeurKPI',
        ),
        migrations.DeleteModel(
            name='DashboardKPI',
        ),
        migrations.DeleteModel(
            name='Dashboard',
        ),
        migrations.DeleteModel(
            name='KPI',
        ),
    ]
