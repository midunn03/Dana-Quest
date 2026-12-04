# Generated manually for Event full catalog fields (safe slug backfill for existing rows)

from django.db import migrations, models
import django.db.models.deletion
from django.utils.text import slugify
import pixels.models


def populate_event_slugs(apps, schema_editor):
    Event = apps.get_model('events', 'Event')
    used = set(Event.objects.exclude(slug='').values_list('slug', flat=True))
    for event in Event.objects.all().order_by('pk'):
        if event.slug:
            continue
        base = slugify((event.title or '').replace('đ', 'd').replace('Đ', 'D'))[:100] or f'su-kien-{event.pk}'
        candidate = base
        number = 2
        while candidate in used:
            suffix = f'-{number}'
            candidate = f'{base[:120 - len(suffix)]}{suffix}'
            number += 1
        event.slug = candidate
        event.save(update_fields=['slug'])
        used.add(candidate)


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0002_event_is_featured_event_notify_before_minutes_and_more'),
        ('pixels', '0007_place_metadata_and_photo_source'),
    ]

    operations = [
        migrations.AddField(
            model_name='event',
            name='all_day',
            field=models.BooleanField(default=False, help_text='Bật nếu sự kiện chỉ có ngày, chưa có giờ cụ thể (không tự động gửi lời nhắc trước 30 phút).', verbose_name='Cả ngày / chưa có giờ chi tiết'),
        ),
        migrations.AddField(
            model_name='event',
            name='area',
            field=models.CharField(blank=True, help_text='Dùng cho bộ lọc trên trang Sự kiện (vd: Sông Hàn, Ven biển, Hội An).', max_length=80, verbose_name='Khu vực'),
        ),
        migrations.AddField(
            model_name='event',
            name='image',
            field=models.ImageField(blank=True, upload_to='events/', validators=[pixels.models.validate_photo], verbose_name='Ảnh bìa sự kiện'),
        ),
        migrations.AddField(
            model_name='event',
            name='image_fallback',
            field=models.CharField(blank=True, help_text='Tên ảnh trong thư mục /photos/ (không cần .jpg) khi chưa tải ảnh lên.', max_length=120, verbose_name='Mã ảnh tĩnh dự phòng'),
        ),
        migrations.AddField(
            model_name='event',
            name='location_text',
            field=models.CharField(blank=True, help_text='Dùng khi sự kiện tổ chức ở địa điểm ngoài danh sách bản đồ (vd: Ariyana Convention Centre, Phố cổ Hội An).', max_length=200, verbose_name='Địa chỉ / nơi tổ chức'),
        ),
        migrations.AddField(
            model_name='event',
            name='price_label',
            field=models.CharField(blank=True, default='Kiểm tra nguồn', help_text='Ví dụ: Miễn phí, Kiểm tra nguồn, 50.000đ.', max_length=80, verbose_name='Chi phí'),
        ),
        migrations.AddField(
            model_name='event',
            name='schedule_label',
            field=models.CharField(blank=True, help_text='Để trống để tự ghép từ ngày/giờ. Ví dụ: 21:00 tối thứ Sáu, thứ Bảy và Chủ nhật.', max_length=200, verbose_name='Nhãn lịch hiển thị'),
        ),
        migrations.AddField(
            model_name='event',
            name='slug',
            field=models.SlugField(blank=True, default='', help_text='Để trống để tự tạo từ tên sự kiện. Dùng làm đường dẫn #/su-kien/<mã>.', max_length=120, verbose_name='Mã sự kiện'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='event',
            name='status',
            field=models.CharField(choices=[('confirmed', 'Đã xác nhận'), ('expected', 'Lịch dự kiến'), ('cancelled', 'Đã hủy')], default='confirmed', help_text='Lịch dự kiến hoặc đã hủy sẽ không tự động bật lời nhắc.', max_length=12, verbose_name='Trạng thái lịch'),
        ),
        migrations.AddField(
            model_name='event',
            name='tips',
            field=models.TextField(blank=True, verbose_name='Lưu ý trước khi đến'),
        ),
        migrations.AlterField(
            model_name='event',
            name='end_time',
            field=models.TimeField(blank=True, null=True, verbose_name='Giờ kết thúc'),
        ),
        migrations.AlterField(
            model_name='event',
            name='kind',
            field=models.CharField(choices=[('show', 'Biểu diễn / trình diễn'), ('festival', 'Lễ hội'), ('culture', 'Văn hóa'), ('market', 'Chợ / hội chợ'), ('other', 'Khác')], default='show', max_length=12, verbose_name='Loại'),
        ),
        migrations.AlterField(
            model_name='event',
            name='place',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='events', to='pixels.place', verbose_name='Địa điểm trên bản đồ'),
        ),
        migrations.AlterField(
            model_name='event',
            name='source_url',
            field=models.URLField(blank=True, max_length=500, verbose_name='Link nguồn thông tin'),
        ),
        migrations.AlterField(
            model_name='event',
            name='start_time',
            field=models.TimeField(blank=True, null=True, verbose_name='Giờ bắt đầu'),
        ),
        migrations.AlterField(
            model_name='event',
            name='weekdays',
            field=models.CharField(blank=True, help_text='Để trống = diễn ra mọi ngày trong khoảng ngày bên dưới. Ví dụ chọn Thứ 6 + Thứ 7 + Chủ nhật.', max_length=20, verbose_name='Lặp vào các thứ'),
        ),
        migrations.RunPython(populate_event_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='event',
            name='slug',
            field=models.SlugField(blank=True, help_text='Để trống để tự tạo từ tên sự kiện. Dùng làm đường dẫn #/su-kien/<mã>.', max_length=120, unique=True, verbose_name='Mã sự kiện'),
        ),
    ]
