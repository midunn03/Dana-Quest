"""Đồng bộ sự kiện từ nguồn mã nguồn (shared/city-events.json) vào Django Event.

Chỉ điền vào ô đang TRỐNG để không ghi đè nội dung admin đã chỉnh sửa.
"""
import json
from datetime import datetime, time
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile

from pixels.models import Place
from .models import Event

CATEGORY_TO_KIND = {
    'biểu diễn': 'show',
    'lễ hội': 'festival',
    'văn hóa': 'culture',
    'chợ / hội chợ': 'market',
    'chợ': 'market',
}


def _project_root():
    return Path(settings.BASE_DIR).parent


def _load_city_events():
    path = Path(getattr(settings, 'CITY_EVENTS_JSON', _project_root() / 'shared' / 'city-events.json'))
    if not path.exists():
        return []
    with open(path, encoding='utf-8') as handle:
        data = json.load(handle)
    return data if isinstance(data, list) else []


def _resolve_event_photo(image_slug):
    if not image_slug or not isinstance(image_slug, str):
        return None
    slug = image_slug.strip().lstrip('/').replace('\\', '/')
    if not slug or '..' in Path(slug).parts:
        return None
    photos_dir = _project_root() / 'public' / 'photos'
    for candidate in (photos_dir / slug, photos_dir / f'{slug}.jpg', photos_dir / f'{slug}.png', photos_dir / f'{slug}.webp'):
        if candidate.is_file():
            return candidate
    return None


def _parse_iso(value):
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def sync_events_from_source(include_photos=True, replace_samples=False):
    """Nạp các sự kiện từ shared/city-events.json vào bảng events.Event.

    Trả về tuple (created, filled, photos_added, samples_removed).
    """
    records = _load_city_events()
    created = filled = photos_added = samples_removed = 0

    for record in records:
        if not isinstance(record, dict) or not record.get('id') or not record.get('title'):
            continue
        slug = record['id']
        place = None
        if record.get('destinationId'):
            place = Place.objects.filter(slug=record['destinationId']).first()

        category_key = (record.get('category') or '').strip().lower()
        kind = CATEGORY_TO_KIND.get(category_key, 'other')
        all_day = bool(record.get('allDay', False))
        status = record.get('status') if record.get('status') in ('confirmed', 'expected', 'cancelled') else 'confirmed'

        weekdays = ''
        start_date = None
        end_date = None
        start_time = None
        end_time = None
        notify_radius_m = 0
        notify_before_minutes = 60
        is_featured = True

        if record.get('recurring') == 'dragon-weekend':
            # Thứ 6 (4), Thứ 7 (5), Chủ nhật (6) lúc 21:00–21:20
            weekdays = '4,5,6'
            start_time = time(21, 0)
            end_time = time(21, 20)
            notify_radius_m = 2000
            notify_before_minutes = 30
            is_featured = False
            all_day = False
        else:
            start_dt = _parse_iso(record.get('startAt'))
            end_dt = _parse_iso(record.get('endAt'))
            if start_dt:
                start_date = start_dt.date()
                if not all_day:
                    start_time = start_dt.time().replace(tzinfo=None)
            if end_dt:
                end_date = end_dt.date()
                if not all_day:
                    end_time = end_dt.time().replace(tzinfo=None)
            if not all_day and (start_time is None or end_time is None):
                all_day = True

        defaults = {
            'title': record['title'][:140],
            'description': record.get('summary', ''),
            'kind': kind,
            'place': place,
            'location_text': record.get('location', '')[:200],
            'area': record.get('area', '')[:80],
            'price_label': (record.get('price') or 'Kiểm tra nguồn')[:80],
            'status': status,
            'weekdays': weekdays,
            'start_date': start_date,
            'end_date': end_date,
            'all_day': all_day,
            'schedule_label': record.get('scheduleLabel', '')[:200],
            'start_time': start_time,
            'end_time': end_time,
            'notify_radius_m': notify_radius_m,
            'notify_before_minutes': notify_before_minutes,
            'is_featured': is_featured,
            'source_url': record.get('sourceUrl', '')[:500],
            'tips': record.get('tips', ''),
            'image_fallback': record.get('image', '')[:120],
            'is_active': True,
        }

        event, is_new = Event.objects.get_or_create(slug=slug, defaults=defaults)
        changed = False
        if not is_new:
            for field in (
                'description', 'location_text', 'area', 'schedule_label',
                'source_url', 'tips', 'image_fallback', 'weekdays',
                'start_date', 'end_date', 'start_time', 'end_time',
            ):
                current = getattr(event, field)
                value = defaults[field]
                if current in (None, '') and value not in (None, ''):
                    setattr(event, field, value)
                    changed = True
            if event.place is None and place is not None:
                event.place = place
                changed = True
            if not event.price_label and defaults['price_label']:
                event.price_label = defaults['price_label']
                changed = True
        else:
            changed = True

        if include_photos and not event.image:
            photo_file = _resolve_event_photo(record.get('image'))
            if photo_file is not None:
                event.image.save(photo_file.name, ContentFile(photo_file.read_bytes()), save=False)
                photos_added += 1
                changed = True

        if changed:
            event.save()
            created += int(is_new)
            filled += int(not is_new)

    if replace_samples:
        deleted_count, _ = Event.objects.filter(title__endswith='(mẫu)').delete()
        samples_removed = deleted_count

    return created, filled, photos_added, samples_removed
