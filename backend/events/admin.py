from django import forms
from django.contrib import admin
from django.utils.html import format_html

from .models import WEEKDAYS, Event, make_event_slug


class EventForm(forms.ModelForm):
    weekdays = forms.MultipleChoiceField(
        label='Lặp vào các thứ', required=False, choices=WEEKDAYS, widget=forms.CheckboxSelectMultiple,
        help_text=Event._meta.get_field('weekdays').help_text)

    class Meta:
        model = Event
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.initial['weekdays'] = [str(d) for d in sorted(self.instance.weekday_set())]

    def clean_weekdays(self):
        return ','.join(sorted(self.cleaned_data['weekdays']))

    def clean(self):
        data = super().clean()
        if not data.get('slug') and data.get('title'):
            data['slug'] = make_event_slug(data['title'], self.instance.pk)
        if data.get('start_date') and data.get('end_date') and data['end_date'] < data['start_date']:
            self.add_error('end_date', 'Ngày kết thúc phải sau ngày bắt đầu.')
        if not data.get('all_day') and (data.get('start_time') is None or data.get('end_time') is None):
            self.add_error('start_time', 'Hãy nhập giờ bắt đầu và kết thúc, hoặc bật "Cả ngày / chưa có giờ chi tiết".')
        return data


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    form = EventForm
    list_display = ('title', 'slug', 'place', 'area', 'status', 'when', 'time_window', 'is_featured', 'is_active')
    list_filter = ('is_active', 'status', 'is_featured', 'kind', 'all_day', 'area', 'place')
    list_editable = ('is_active',)
    search_fields = ('title', 'slug', 'description', 'location_text', 'area')
    readonly_fields = ('image_preview',)
    fieldsets = (
        ('Thông tin sự kiện', {
            'fields': ('title', 'slug', 'kind', 'status', 'is_active', 'description', 'tips', 'price_label', 'source_url'),
        }),
        ('Địa điểm & khu vực', {
            'fields': ('place', 'location_text', 'area'),
        }),
        ('Ảnh bìa', {
            'fields': ('image', 'image_preview', 'image_fallback'),
        }),
        ('Thời gian', {
            'fields': ('all_day', 'schedule_label', 'weekdays', 'start_date', 'end_date', 'start_time', 'end_time'),
        }),
        ('Thông báo cho người chơi', {
            'fields': ('notify_radius_m', 'notify_before_minutes', 'is_featured'),
        }),
    )

    @admin.display(description='Xem trước ảnh')
    def image_preview(self, obj):
        if not obj or not obj.pk or not obj.image:
            return '—'
        return format_html('<img src="{}" style="height:80px;border-radius:6px;background:#eee">', obj.image.url)

    @admin.display(description='Lặp')
    def when(self, obj):
        names = dict(WEEKDAYS)
        days = sorted(obj.weekday_set())
        return ', '.join(names[d] for d in days) if days else 'Mọi ngày'

    @admin.display(description='Khung giờ')
    def time_window(self, obj):
        if obj.all_day:
            return 'Cả ngày'
        if obj.start_time and obj.end_time:
            return f'{obj.start_time.strftime("%H:%M")}–{obj.end_time.strftime("%H:%M")}'
        return '—'
