from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify

from pixels.models import PHOTO_BYTES, PHOTO_SIDE, shrink_upload, validate_photo

VN_TZ = ZoneInfo('Asia/Ho_Chi_Minh')
WEEKDAYS = [(0, 'Thứ 2'), (1, 'Thứ 3'), (2, 'Thứ 4'), (3, 'Thứ 5'), (4, 'Thứ 6'), (5, 'Thứ 7'), (6, 'Chủ nhật')]
EVENT_CATEGORY_LABELS = {
    'show': 'Biểu diễn',
    'festival': 'Lễ hội',
    'culture': 'Văn hóa',
    'market': 'Chợ / hội chợ',
    'other': 'Khác',
}


def make_event_slug(title, exclude_pk=None):
    """Mã sự kiện không dấu, không trùng (vd: 'Cầu Rồng phun lửa' -> 'cau-rong-phun-lua')."""
    base = slugify((title or '').replace('đ', 'd').replace('Đ', 'D'))[:100] or 'su-kien'
    slug, number = base, 2
    queryset = Event.objects.exclude(pk=exclude_pk) if exclude_pk else Event.objects.all()
    while queryset.filter(slug=slug).exists():
        suffix = f'-{number}'
        slug = f'{base[:120 - len(suffix)]}{suffix}'
        number += 1
    return slug


class Event(models.Model):
    """Một sự kiện (một lần hoặc lặp hàng tuần) hiển thị trên trang Sự kiện và bản đồ."""

    KINDS = [
        ('show', 'Biểu diễn / trình diễn'),
        ('festival', 'Lễ hội'),
        ('culture', 'Văn hóa'),
        ('market', 'Chợ / hội chợ'),
        ('other', 'Khác'),
    ]
    STATUSES = [
        ('confirmed', 'Đã xác nhận'),
        ('expected', 'Lịch dự kiến'),
        ('cancelled', 'Đã hủy'),
    ]

    slug = models.SlugField(
        'Mã sự kiện', max_length=120, unique=True, blank=True,
        help_text='Để trống để tự tạo từ tên sự kiện. Dùng làm đường dẫn #/su-kien/<mã>.')
    title = models.CharField('Tên sự kiện', max_length=140)
    description = models.TextField('Mô tả ngắn', blank=True)
    kind = models.CharField('Loại', max_length=12, choices=KINDS, default='show')
    place = models.ForeignKey('pixels.Place', verbose_name='Địa điểm trên bản đồ', null=True, blank=True,
                              on_delete=models.SET_NULL, related_name='events')
    location_text = models.CharField(
        'Địa chỉ / nơi tổ chức', max_length=200, blank=True,
        help_text='Dùng khi sự kiện tổ chức ở địa điểm ngoài danh sách bản đồ (vd: Ariyana Convention Centre, Phố cổ Hội An).')
    area = models.CharField(
        'Khu vực', max_length=80, blank=True,
        help_text='Dùng cho bộ lọc trên trang Sự kiện (vd: Sông Hàn, Ven biển, Hội An).')
    price_label = models.CharField(
        'Chi phí', max_length=80, blank=True, default='Kiểm tra nguồn',
        help_text='Ví dụ: Miễn phí, Kiểm tra nguồn, 50.000đ.')
    status = models.CharField(
        'Trạng thái lịch', max_length=12, choices=STATUSES, default='confirmed',
        help_text='Lịch dự kiến hoặc đã hủy sẽ không tự động bật lời nhắc.')
    weekdays = models.CharField(
        'Lặp vào các thứ', max_length=20, blank=True,
        help_text='Để trống = diễn ra mọi ngày trong khoảng ngày bên dưới. Ví dụ chọn Thứ 6 + Thứ 7 + Chủ nhật.')
    start_date = models.DateField('Từ ngày', null=True, blank=True, help_text='Để trống = không giới hạn.')
    end_date = models.DateField('Đến ngày', null=True, blank=True, help_text='Để trống = không giới hạn. Sự kiện một ngày: nhập cùng ngày ở cả hai ô.')
    all_day = models.BooleanField(
        'Cả ngày / chưa có giờ chi tiết', default=False,
        help_text='Bật nếu sự kiện chỉ có ngày, chưa có giờ cụ thể (không tự động gửi lời nhắc trước 30 phút).')
    schedule_label = models.CharField(
        'Nhãn lịch hiển thị', max_length=200, blank=True,
        help_text='Để trống để tự ghép từ ngày/giờ. Ví dụ: 21:00 tối thứ Sáu, thứ Bảy và Chủ nhật.')
    start_time = models.TimeField('Giờ bắt đầu', null=True, blank=True)
    end_time = models.TimeField('Giờ kết thúc', null=True, blank=True)
    is_active = models.BooleanField('Đang bật', default=True)
    # Thông báo cho người chơi
    notify_radius_m = models.PositiveIntegerField(
        'Báo cho người chơi trong bán kính (mét)', default=1500,
        help_text='Người chơi đang ở cách địa điểm không quá chừng này mét sẽ nhận thông báo khi sự kiện sắp/đang diễn ra. Nhập 0 để không báo theo khoảng cách. Cần chọn địa điểm.')
    notify_before_minutes = models.PositiveIntegerField(
        'Báo trước (phút)', default=30, help_text='Báo trước giờ bắt đầu chừng này phút (vẫn báo nếu sự kiện đang diễn ra).')
    is_featured = models.BooleanField(
        'Hoạt động nổi bật của Đà Nẵng', default=False,
        help_text='Bật: báo cho mọi người chơi đang mở ứng dụng, dù họ ở xa địa điểm.')
    source_url = models.URLField('Link nguồn thông tin', max_length=500, blank=True)
    tips = models.TextField('Lưu ý trước khi đến', blank=True)
    image = models.ImageField('Ảnh bìa sự kiện', upload_to='events/', blank=True, validators=[validate_photo])
    image_fallback = models.CharField(
        'Mã ảnh tĩnh dự phòng', max_length=120, blank=True,
        help_text='Tên ảnh trong thư mục /photos/ (không cần .jpg) khi chưa tải ảnh lên.')

    class Meta:
        ordering = ['start_time', 'title']
        verbose_name = 'sự kiện'
        verbose_name_plural = 'sự kiện'

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'Ngày kết thúc phải sau ngày bắt đầu.'})
        if not self.all_day and (self.start_time is None or self.end_time is None):
            raise ValidationError('Hãy nhập cả giờ bắt đầu và giờ kết thúc, hoặc bật "Cả ngày / chưa có giờ chi tiết".')

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_event_slug(self.title, self.pk)
        if self.image:
            shrink_upload(self.image, PHOTO_SIDE, PHOTO_BYTES)
        super().save(*args, **kwargs)

    def weekday_set(self):
        return {int(x) for x in self.weekdays.split(',') if x.strip().isdigit()}

    def occurs_on(self, day: date) -> bool:
        if not self.is_active or self.status == 'cancelled':
            return False
        if self.start_date and day < self.start_date:
            return False
        if self.end_date and day > self.end_date:
            return False
        days = self.weekday_set()
        return not days or day.weekday() in days

    def occurrences(self, first: date, last: date):
        """Các lần diễn ra (start, end) theo giờ Việt Nam trong [first, last]."""
        if not self.all_day and (self.start_time is None or self.end_time is None):
            return
        day = first
        while day <= last:
            if self.occurs_on(day):
                if self.all_day:
                    start = datetime.combine(day, time(0, 0), tzinfo=VN_TZ)
                    end = datetime.combine(day, time(23, 59, 59), tzinfo=VN_TZ)
                else:
                    start = datetime.combine(day, self.start_time, tzinfo=VN_TZ)
                    end = datetime.combine(day, self.end_time, tzinfo=VN_TZ)
                    if end <= start:  # qua nửa đêm
                        end += timedelta(days=1)
                yield start, end
            day += timedelta(days=1)

    def computed_schedule_label(self) -> str:
        if self.schedule_label.strip():
            return self.schedule_label.strip()
        parts = []
        if not self.all_day and self.start_time:
            time_part = self.start_time.strftime('%H:%M')
            if self.end_time:
                time_part += f'–{self.end_time.strftime("%H:%M")}'
            parts.append(time_part)
        days = sorted(self.weekday_set())
        if days:
            names = dict(WEEKDAYS)
            parts.append(', '.join(names[d] for d in days if d in names))
        if self.start_date and self.end_date:
            if self.start_date == self.end_date:
                parts.append(self.start_date.strftime('%d/%m/%Y'))
            else:
                parts.append(f'{self.start_date.strftime("%d/%m")} đến {self.end_date.strftime("%d/%m/%Y")}')
        elif self.start_date:
            parts.append(f'Từ {self.start_date.strftime("%d/%m/%Y")}')
        elif self.end_date:
            parts.append(f'Đến {self.end_date.strftime("%d/%m/%Y")}')
        if self.all_day:
            parts.append('cả ngày')
        return ' · '.join(parts) or 'Đang cập nhật lịch'

    def to_catalog_item(self, now: datetime) -> dict:
        """Biểu diễn sự kiện theo định dạng CityEvent dùng chung cho trang #/su-kien và nhắc lịch."""
        item = {
            'id': self.slug or f'event-{self.pk}',
            'title': self.title,
            'summary': self.description,
            'location': self.location_text or (f'{self.place.name}, Đà Nẵng' if self.place else 'Đà Nẵng'),
            'scheduleLabel': self.computed_schedule_label(),
            'sourceUrl': self.source_url,
            'status': self.status,
            'category': EVENT_CATEGORY_LABELS.get(self.kind, 'Khác'),
            'area': self.area or (self.place.area if self.place and self.place.area else 'Đà Nẵng'),
            'price': self.price_label or 'Kiểm tra nguồn',
            'image': self.image_fallback,
            'tips': self.tips,
        }
        if self.place:
            item['destinationId'] = self.place.slug
        if self.image:
            item['imageUrl'] = self.image.url
        if self.all_day:
            item['allDay'] = True

        days = sorted(self.weekday_set())
        if self.all_day and self.start_date and not days:
            end_d = self.end_date or self.start_date
            item['startAt'] = datetime.combine(self.start_date, time(0, 0), tzinfo=VN_TZ).isoformat()
            item['endAt'] = datetime.combine(end_d, time(23, 59, 59), tzinfo=VN_TZ).isoformat()
        else:
            first = now.date() - timedelta(days=1)
            last = now.date() + timedelta(days=60)
            for start, end in self.occurrences(first, last):
                if end > now:
                    item['startAt'] = start.isoformat()
                    item['endAt'] = end.isoformat()
                    break
            # Gắn quy tắc lặp để client và Node tính đúng lần diễn ra tiếp theo mà không cần gọi lại ngay.
            if days or not (self.start_date and self.end_date and self.start_date == self.end_date):
                js_weekdays = sorted((d + 1) % 7 for d in days)
                start_min = 0 if self.all_day or not self.start_time else (self.start_time.hour * 60 + self.start_time.minute)
                end_min = 1439 if self.all_day or not self.end_time else (self.end_time.hour * 60 + self.end_time.minute)
                recurrence = {
                    'weekdays': js_weekdays,
                    'startMinutes': start_min,
                    'endMinutes': end_min,
                    'allDay': bool(self.all_day),
                }
                if self.start_date:
                    recurrence['startDate'] = self.start_date.isoformat()
                if self.end_date:
                    recurrence['endDate'] = self.end_date.isoformat()
                item['recurrence'] = recurrence

        return item
