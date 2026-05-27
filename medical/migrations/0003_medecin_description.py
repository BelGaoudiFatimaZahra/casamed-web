from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('medical', '0002_medecin_photo_url'),
    ]

    operations = [
        migrations.AddField(
            model_name='medecin',
            name='description',
            field=models.TextField(blank=True, default=''),
        ),
    ]
