from django.core.management.base import BaseCommand

from events.sync_catalog import sync_events_from_source
from game.sync_quests import sync_quests_from_source
from pixels.sync_catalog import sync_places_from_source


class Command(BaseCommand):
    help = (
        'Đồng bộ tự động Địa điểm (destinations.json), Sự kiện (city-events.json) và Quest/Đáp án (questCatalog.json) '
        'vào Django Admin mà không ghi đè nội dung đã sửa tay.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--no-photos', action='store_true', help='Bỏ qua bước nhập ảnh minh họa mặc định.')
        parser.add_argument(
            '--replace-samples',
            action='store_true',
            help='Xóa các sự kiện thử nghiệm có đuôi "(mẫu)" cũ sau khi nhập sự kiện thật từ shared/city-events.json.',
        )

    def handle(self, *args, **options):
        include_photos = not options['no_photos']
        p_created, p_filled, p_photos = sync_places_from_source(include_photos=include_photos)
        self.stdout.write(
            f'Địa điểm: tạo mới {p_created}, bổ sung {p_filled}, nhập {p_photos} ảnh.'
        )
        e_created, e_filled, e_photos, e_removed = sync_events_from_source(
            include_photos=include_photos,
            replace_samples=options['replace_samples'],
        )
        msg = f'Sự kiện: tạo mới {e_created}, bổ sung {e_filled}, nhập {e_photos} ảnh.'
        if e_removed:
            msg += f' Đã dọn {e_removed} sự kiện (mẫu) cũ.'
        self.stdout.write(msg)
        q_created, q_filled, cp_created, cp_filled = sync_quests_from_source()
        self.stdout.write(
            f'Quest: tạo mới {q_created}, bổ sung {q_filled} quest; '
            f'tạo mới {cp_created}, bổ sung {cp_filled} câu hỏi/đáp án.'
        )
