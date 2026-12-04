# Generated manually for Place metadata & PlacePhoto source_url

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pixels', '0006_alter_place_category'),
    ]

    operations = [
        migrations.AddField(
            model_name='place',
            name='coordinate_note',
            field=models.CharField(blank=True, max_length=300, verbose_name='Ghi chú tọa độ'),
        ),
        migrations.AddField(
            model_name='place',
            name='coordinate_source_url',
            field=models.URLField(blank=True, max_length=500, verbose_name='Nguồn tọa độ'),
        ),
        migrations.AddField(
            model_name='place',
            name='source_url',
            field=models.URLField(blank=True, max_length=500, verbose_name='Nguồn thông tin'),
        ),
        migrations.AddField(
            model_name='place',
            name='verification_note',
            field=models.CharField(blank=True, max_length=300, verbose_name='Ghi chú xác minh'),
        ),
        migrations.AddField(
            model_name='placephoto',
            name='source_url',
            field=models.URLField(blank=True, max_length=500, verbose_name='Link nguồn ảnh'),
        ),
    ]
