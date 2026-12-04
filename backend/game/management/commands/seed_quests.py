from django.core.management.base import BaseCommand

from game.sync_quests import sync_quests_from_source


class Command(BaseCommand):
    help = (
        'Nhập toàn bộ Quest, câu hỏi, gợi ý và đáp án từ src/data/questCatalog.json vào Django Admin. '
        'Chỉ điền vào ô còn TRỐNG, không ghi đè chỉnh sửa của admin.'
    )

    def handle(self, *args, **options):
        q_created, q_filled, cp_created, cp_filled = sync_quests_from_source()
        self.stdout.write(
            f'Xong Quest: tạo mới {q_created}, bổ sung {q_filled} quest; '
            f'tạo mới {cp_created}, bổ sung {cp_filled} câu hỏi/đáp án.'
        )
