from datetime import date, time

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase

from events.models import Event
from pixels.models import Place


class EventCatalogSyncTests(TestCase):
    def test_validation_requires_times_unless_all_day(self):
        timed = Event(title='Thiếu giờ', all_day=False)
        with self.assertRaises(ValidationError):
            timed.full_clean()

        all_day = Event(
            title='Sự kiện cả ngày',
            all_day=True,
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
        )
        all_day.full_clean()
        all_day.save()
        self.assertEqual(all_day.slug, 'su-kien-ca-ngay')

    def test_catalog_empty_is_unmanaged_then_managed_after_sync(self):
        empty = self.client.get('/api/events/catalog')
        self.assertEqual(empty.status_code, 200)
        self.assertFalse(empty.json()['managed'])
        self.assertEqual(empty.json()['items'], [])

        Event.objects.create(
            title='Sự kiện thử (mẫu)',
            start_time=time(9, 0),
            end_time=time(10, 0),
        )
        call_command('sync_catalog', '--replace-samples', '--no-photos')
        self.assertEqual(Place.objects.count(), 15)
        self.assertEqual(Event.objects.count(), 3)
        self.assertFalse(Event.objects.filter(title__endswith='(mẫu)').exists())

        dragon = Event.objects.get(slug='cau-rong-phun-lua')
        self.assertEqual(dragon.place.slug, 'cau-rong')
        self.assertEqual(dragon.weekdays, '4,5,6')
        self.assertEqual(dragon.start_time, time(21, 0))
        self.assertEqual(dragon.end_time, time(21, 20))
        self.assertFalse(dragon.all_day)

        christmas = Event.objects.get(slug='christmas-market-2026')
        self.assertTrue(christmas.all_day)
        self.assertIsNone(christmas.start_time)

        # Admin edits are preserved on re-sync
        dragon.description = 'Mô tả sự kiện đã sửa trong admin'
        dragon.save()
        call_command('seed_events', '--no-photos')
        dragon.refresh_from_db()
        self.assertEqual(dragon.description, 'Mô tả sự kiện đã sửa trong admin')

        # API returns live managed catalog and excludes disabled/cancelled items
        Event.objects.filter(slug='christmas-market-2026').update(is_active=False)
        res = self.client.get('/api/events/catalog')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data['managed'])
        ids = {item['id'] for item in data['items']}
        self.assertIn('cau-rong-phun-lua', ids)
        self.assertIn('di-san-van-hoa-viet-nam-2026', ids)
        self.assertNotIn('christmas-market-2026', ids)

        dragon_item = next(item for item in data['items'] if item['id'] == 'cau-rong-phun-lua')
        self.assertEqual(dragon_item['destinationId'], 'cau-rong')
        self.assertEqual(dragon_item['recurrence']['weekdays'], [0, 5, 6])
        self.assertEqual(dragon_item['recurrence']['startMinutes'], 21 * 60)
        self.assertEqual(dragon_item['recurrence']['endMinutes'], 21 * 60 + 20)
