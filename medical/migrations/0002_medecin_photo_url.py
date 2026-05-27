from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='medecin',
            name='photo_url',
            field=models.URLField(blank=True, default=''),
        ),
    ]
