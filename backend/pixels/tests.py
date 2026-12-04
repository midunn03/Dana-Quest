from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase

from pixels.models import Place, PlacePhoto, TransitStation


class TransitStationTests(TestCase):
    def test_transit_station_validation(self):
        station = TransitStation(
            station_id='test-station',
            name='Trạm thử nghiệm',
            transit_type='bike',
            latitude=16.05,
            longitude=108.22,
        )
        station.full_clean()
        station.save()
        self.assertEqual(str(station), 'Trạm thử nghiệm [Xe đạp công cộng (Bike)] (Chưa xác minh)')

        bad_lat = TransitStation(
            station_id='bad-lat',
            name='Lỗi vĩ độ',
            latitude=95.0,
            longitude=108.22,
        )
        with self.assertRaises(ValidationError):
            bad_lat.full_clean()

    def test_seed_transit_command(self):
        call_command('seed_transit')
        self.assertEqual(TransitStation.objects.count(), 13)
        self.assertEqual(TransitStation.objects.filter(verified=True).count(), 0)

        call_command('seed_transit', '--verify-confirmed')
        self.assertEqual(TransitStation.objects.filter(verified=True).count(), 10)

    def test_transit_stations_api_filters_verified_and_active(self):
        TransitStation.objects.create(
            station_id='v-active',
            name='Trạm hiển thị',
            transit_type='bike',
            latitude=16.06,
            longitude=108.22,
            verified=True,
            is_active=True,
            bonus_coins=5,
        )
        TransitStation.objects.create(
            station_id='unverified',
            name='Trạm chưa xác minh',
            transit_type='bike',
            latitude=16.07,
            longitude=108.23,
            verified=False,
            is_active=True,
        )
        TransitStation.objects.create(
            station_id='inactive',
            name='Trạm tạm đóng',
            transit_type='bus',
            latitude=16.08,
            longitude=108.24,
            verified=True,
            is_active=False,
        )

        response = self.client.get('/api/pixel/transit/stations')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        ids = [item['id'] for item in data['stations']]
        self.assertIn('v-active', ids)
        self.assertNotIn('unverified', ids)
        self.assertNotIn('inactive', ids)


class PlaceCatalogSyncTests(TestCase):
    def test_seed_places_imports_from_source_without_overwriting_admin_edits(self):
        Place.objects.create(
            slug='cau-rong',
            name='Cầu Rồng',
            description='Mô tả admin đã chỉnh tay',
            latitude=16.0611,
            longitude=108.2277,
        )
        call_command('seed_places')
        self.assertEqual(Place.objects.count(), 15)
        cau_rong = Place.objects.get(slug='cau-rong')
        self.assertEqual(cau_rong.description, 'Mô tả admin đã chỉnh tay')
        self.assertTrue(cau_rong.source_url.startswith('https://'))
        self.assertGreaterEqual(PlacePhoto.objects.filter(place=cau_rong).count(), 1)

        # Re-running is idempotent and does not duplicate photos
        photo_count = PlacePhoto.objects.count()
        call_command('seed_places')
        self.assertEqual(Place.objects.count(), 15)
        self.assertEqual(PlacePhoto.objects.count(), photo_count)

    def test_places_api_reflects_add_edit_and_disable(self):
        call_command('seed_places', '--no-photos')
        Place.objects.create(
            slug='mi-quang-moi',
            name='Mì Quảng Mới',
            category='food',
            latitude=16.068,
            longitude=108.221,
            area='Hải Châu, Đà Nẵng',
        )
        Place.objects.filter(slug='bai-bien-nam-o').update(is_active=False)

        response = self.client.get('/api/pixel/places')
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['managed'])
        ids = {item['id'] for item in payload['places']}
        self.assertIn('mi-quang-moi', ids)
        self.assertNotIn('bai-bien-nam-o', ids)
        food_item = next(item for item in payload['places'] if item['id'] == 'mi-quang-moi')
        self.assertEqual(food_item['category'], 'food')
        self.assertEqual(food_item['name'], 'Mì Quảng Mới')
