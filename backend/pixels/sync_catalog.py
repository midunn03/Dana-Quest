"""Đồng bộ địa điểm từ nguồn mã nguồn (src/data/destinations.json) vào Django Place.

Chỉ điền các trường đang TRỐNG để không ghi đè chỉnh sửa của admin.
"""
import json
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile

from .models import Place, PlacePhoto

SEED_FALLBACK = Path(__file__).resolve().parent / 'seed_places.json'


def _project_root():
    return Path(settings.BASE_DIR).parent


def _load_seed_defaults():
    if not SEED_FALLBACK.exists():
        return {}
    try:
        with open(SEED_FALLBACK, encoding='utf-8') as handle:
            return {item['slug']: item for item in json.load(handle) if isinstance(item, dict) and item.get('slug')}
    except (OSError, ValueError, KeyError):
        return {}


def _load_source_records():
    source_path = Path(getattr(settings, 'DESTINATIONS_JSON', _project_root() / 'src' / 'data' / 'destinations.json'))
    defaults = _load_seed_defaults()
    records = []
    if source_path.exists():
        with open(source_path, encoding='utf-8') as handle:
            for item in json.load(handle):
                slug = item['id']
                extra = defaults.get(slug, {})
                pos = item.get('position') or [None, None]
                records.append({
                    'slug': slug,
                    'name': item['name'],
                    'category': item.get('category') or extra.get('category') or 'landmark',
                    'latitude': pos[0] if len(pos) >= 2 else extra.get('latitude'),
                    'longitude': pos[1] if len(pos) >= 2 else extra.get('longitude'),
                    'area': item.get('location') or extra.get('area') or '',
                    'tags': item.get('tags') or extra.get('tags') or [],
                    'highlight_reason': item.get('highlightReason') or extra.get('highlight_reason') or '',
                    'description': item.get('description') or extra.get('description') or '',
                    'detail': item.get('detail') or extra.get('detail') or '',
                    'activities': item.get('suggestedActivities') or extra.get('activities') or [],
                    'hours': extra.get('hours', ''),
                    'hours_note': extra.get('hours_note', ''),
                    'address': extra.get('address') or item.get('location') or '',
                    'featured_score': item.get('featuredScore', extra.get('featured_score', 50)),
                    'marker_meters': item.get('markerMeters', extra.get('marker_meters', 200)),
                    'source_url': item.get('sourceUrl', ''),
                    'coordinate_source_url': item.get('coordinateSourceUrl', ''),
                    'coordinate_note': item.get('coordinateNote', ''),
                    'verification_note': item.get('verificationNote', ''),
                    'photo': item.get('photo', ''),
                    'photo_credit': item.get('photoCredit', ''),
                    'photo_source_url': item.get('photoSourceUrl', ''),
                })
        return records

    for extra in defaults.values():
        records.append({
            'slug': extra['slug'],
            'name': extra['name'],
            'category': extra.get('category', 'landmark'),
            'latitude': extra.get('latitude'),
            'longitude': extra.get('longitude'),
            'area': extra.get('area', ''),
            'tags': extra.get('tags', []),
            'highlight_reason': extra.get('highlight_reason', ''),
            'description': extra.get('description', ''),
            'detail': extra.get('detail', ''),
            'activities': extra.get('activities', []),
            'hours': extra.get('hours', ''),
            'hours_note': extra.get('hours_note', ''),
            'address': extra.get('address', ''),
            'featured_score': extra.get('featured_score', 50),
            'marker_meters': extra.get('marker_meters', 200),
            'source_url': '',
            'coordinate_source_url': '',
            'coordinate_note': '',
            'verification_note': '',
            'photo': '',
            'photo_credit': '',
            'photo_source_url': '',
        })
    return records


def _resolve_public_photo(photo_path):
    if not photo_path or not isinstance(photo_path, str):
        return None
    rel = photo_path.lstrip('/').replace('\\', '/')
    if '..' in Path(rel).parts:
        return None
    candidate = _project_root() / 'public' / rel
    return candidate if candidate.is_file() else None


def sync_places_from_source(include_photos=True):
    """Nạp các địa điểm từ src/data/destinations.json vào bảng pixels.Place.

    Trả về tuple (created, filled, photos_added).
    """
    records = _load_source_records()
    created = filled = photos_added = 0

    for record in records:
        place, is_new = Place.objects.get_or_create(slug=record['slug'], defaults={'name': record['name']})
        values = {
            'category': record['category'],
            'latitude': record['latitude'],
            'longitude': record['longitude'],
            'area': record['area'],
            'tags': ', '.join(record['tags']),
            'highlight_reason': record['highlight_reason'],
            'description': record['description'],
            'detail': record['detail'],
            'activities': '\n'.join(record['activities']),
            'hours': record['hours'],
            'hours_note': record['hours_note'],
            'address': record['address'],
            'source_url': record['source_url'],
            'coordinate_source_url': record['coordinate_source_url'],
            'coordinate_note': record['coordinate_note'],
            'verification_note': record['verification_note'],
        }
        changed = False
        for field, value in values.items():
            current = getattr(place, field)
            if current in (None, '') and value not in (None, ''):
                setattr(place, field, value)
                changed = True
        if is_new:
            place.featured_score = record['featured_score']
            place.marker_meters = record['marker_meters']
            changed = True
        if changed:
            place.save()
            created += int(is_new)
            filled += int(not is_new)

        if include_photos and not place.photos.exists():
            photo_file = _resolve_public_photo(record.get('photo'))
            if photo_file is not None:
                photo_obj = PlacePhoto(
                    place=place,
                    caption=place.name[:160],
                    credit=(record.get('photo_credit') or '')[:160],
                    source_url=(record.get('photo_source_url') or '')[:500],
                    order=0,
                )
                photo_obj.image.save(photo_file.name, ContentFile(photo_file.read_bytes()), save=False)
                photo_obj.save()
                photos_added += 1

    return created, filled, photos_added
