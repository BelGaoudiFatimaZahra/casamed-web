from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0010_medecin_prix_consultation'),
    ]

    operations = [
        migrations.AddField(
            model_name='rendezvous',
            name='diagnostic',
            field=models.TextField(blank=True, default='', help_text='Diagnostic etabli par le medecin'),
        ),
        migrations.AddField(
            model_name='rendezvous',
            name='ordonnance',
            field=models.TextField(blank=True, default='', help_text='Prescriptions / ordonnance'),
        ),
        migrations.AddField(
            model_name='rendezvous',
            name='notes_medecin',
            field=models.TextField(blank=True, default='', help_text='Notes privees du medecin'),
        ),
    ]
