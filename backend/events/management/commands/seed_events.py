from django.core.management.base import BaseCommand

from events.sync_catalog import sync_events_from_source


class Command(BaseCommand):
    help = (
        'Nhập toàn bộ sự kiện từ shared/city-events.json (kèm ảnh và liên kết địa điểm) vào Django Admin. '
        'Chỉ điền vào ô còn TRỐNG, không ghi đè nội dung bạn đã sửa.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--no-photos',
            action='store_true',
            help='Không tự nhập ảnh từ public/photos/ vào trường ảnh bìa.',
        )
        parser.add_argument(
            '--replace-samples',
            action='store_true',
            help='Xóa các sự kiện thử nghiệm có đuôi "(mẫu)" cũ sau khi nhập dữ liệu thật.',
        )

    def handle(self, *args, **options):
        created, filled, photos, removed = sync_events_from_source(
            include_photos=not options['no_photos'],
            replace_samples=options['replace_samples'],
        )
        msg = f'Xong sự kiện: tạo mới {created}, bổ sung {filled}, nhập {photos} ảnh.'
        if removed:
            msg += f' Đã xóa {removed} sự kiện (mẫu) cũ.'
        self.stdout.write(msg)
