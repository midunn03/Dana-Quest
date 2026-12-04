from django.core.management.base import BaseCommand

from pixels.sync_catalog import sync_places_from_source


class Command(BaseCommand):
    help = (
        'Nhập toàn bộ địa điểm từ src/data/destinations.json (kèm giờ mở cửa và ảnh mặc định) vào Django Admin. '
        'Chỉ điền vào ô còn TRỐNG, không ghi đè nội dung bạn đã sửa. Chạy lại nhiều lần vẫn an toàn.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--no-photos',
            action='store_true',
            help='Không tự nhập ảnh từ public/photos/ vào PlacePhoto.',
        )

    def handle(self, *args, **options):
        created, filled, photos = sync_places_from_source(include_photos=not options['no_photos'])
        self.stdout.write(
            f'Xong địa điểm: tạo mới {created}, bổ sung chỗ trống cho {filled} địa điểm đã có, nhập {photos} ảnh.'
        )
