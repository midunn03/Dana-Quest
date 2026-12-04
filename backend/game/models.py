from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify


class GameState(models.Model):
    """Tiến độ nhiệm vụ, xu và voucher của một người chơi (dạng JSON, có số phiên bản)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='game_state')
    revision = models.PositiveIntegerField('Phiên bản', default=0)
    state = models.JSONField('Tiến độ', default=dict)
    updated = models.DateTimeField('Cập nhật', auto_now=True)

    class Meta:
        verbose_name = 'tiến độ người chơi'
        verbose_name_plural = 'tiến độ người chơi'

    def __str__(self):
        return f'Tiến độ của {self.user.username}'


class GameStateBackup(models.Model):
    """Pre-reset progress snapshot; existing photo rows stay intact."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='game_state_backups')
    revision = models.PositiveIntegerField()
    state = models.JSONField()
    photos = models.JSONField(default=list)
    created = models.DateTimeField(auto_now_add=True)


class QuestRunState(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='quest_run_state')
    state = models.JSONField(default=dict)
    updated = models.DateTimeField(auto_now=True)


class QuestActivationCode(models.Model):
    digest = models.CharField(max_length=64, unique=True)
    quest_id = models.CharField(max_length=100)
    expires_at = models.BigIntegerField()
    created_ms = models.BigIntegerField()
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    redeemed_at = models.BigIntegerField(null=True, blank=True)
    revoked = models.BooleanField(default=False)


class QuestCodeAttempts(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.BigIntegerField(default=0)


class GamePhoto(models.Model):
    """Ảnh nhiệm vụ của người chơi. Lưu trong cơ sở dữ liệu (riêng tư), không để ở thư mục /media công khai."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='game_photos')
    key = models.CharField('Mã ảnh', max_length=80, help_text='điểm-đến:nhiệm-vụ')
    destination_id = models.CharField('Địa điểm', max_length=60)
    mission_id = models.CharField('Nhiệm vụ', max_length=40)
    data = models.BinaryField('Ảnh JPEG')
    created_ms = models.BigIntegerField('Thời điểm (ms)')
    quarantined = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'key'], name='one_photo_per_mission')]
        ordering = ['created_ms']
        verbose_name = 'ảnh nhiệm vụ'
        verbose_name_plural = 'ảnh nhiệm vụ'

    def __str__(self):
        return f'{self.user.username} · {self.key}'


class StreakMilestone(models.Model):
    """Cấu hình mốc thưởng chuỗi ngày (Streak) khám phá."""

    days = models.PositiveIntegerField('Số ngày mốc', unique=True, help_text='Ví dụ: 3, 7, 14, 30 ngày')
    bonus_coins = models.PositiveIntegerField('Xu thưởng', default=10)
    bonus_xp = models.PositiveIntegerField('XP thưởng', default=20)
    message = models.CharField('Thông báo chúc mừng', max_length=200, blank=True)
    is_active = models.BooleanField('Kích hoạt', default=True)

    class Meta:
        ordering = ['days']
        verbose_name = 'mốc thưởng streak'
        verbose_name_plural = 'các mốc thưởng streak'

    def __str__(self):
        return f'Mốc {self.days} ngày (+{self.bonus_coins} xu)'


class BadgeTheme(models.Model):
    """Chu de bo suu tap huy hieu (vi du: Cau Da Nang, Bien, Am thuc, Van hoa Cham)."""

    slug = models.SlugField('Ma dinh danh', max_length=50, unique=True)
    name = models.CharField('Ten chu de', max_length=100)
    description = models.TextField('Mo ta chu de', blank=True)
    icon = models.CharField('Bieu tuong dai dien', max_length=30, default='🏆')
    order = models.PositiveIntegerField('Thu tu hien thi', default=0)
    completion_bonus_coins = models.PositiveIntegerField('Xu thuong khi hoan thanh bo', default=50)
    completion_bonus_xp = models.PositiveIntegerField('XP thuong khi hoan thanh bo', default=100)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'chu de huy hieu'
        verbose_name_plural = 'cac chu de huy hieu'

    def __str__(self):
        return self.name


class Badge(models.Model):
    """Huy hieu trong bo suu tap."""

    RARITY_CHOICES = [
        ('common', 'Thuong'),
        ('rare', 'Hiem'),
        ('legendary', 'Huyen thoai'),
    ]

    theme = models.ForeignKey(BadgeTheme, on_delete=models.CASCADE, related_name='badges', verbose_name='Chu de')
    badge_id = models.CharField('Ma huy hieu', max_length=60, unique=True)
    title = models.CharField('Ten huy hieu', max_length=100)
    description = models.TextField('Mo ta dieu kien dat duoc', blank=True)
    rarity = models.CharField('Do hiem', max_length=20, choices=RARITY_CHOICES, default='common')
    icon_placeholder = models.CharField('Bieu tuong giu cho', max_length=30, default='🎖️')
    image = models.ImageField('Hinh anh huy hieu', upload_to='badges/', blank=True, null=True)
    required_destinations = models.JSONField('Danh sach dia diem yeu cau', default=list, blank=True)
    required_count = models.PositiveIntegerField('So luong yeu cau', default=1)
    bonus_coins = models.PositiveIntegerField('Xu thuong', default=10)
    bonus_xp = models.PositiveIntegerField('XP thuong', default=20)
    order = models.PositiveIntegerField('Thu tu hien thi', default=0)
    is_active = models.BooleanField('Kich hoat', default=True)

    class Meta:
        ordering = ['theme__order', 'order', 'id']
        verbose_name = 'huy hieu'
        verbose_name_plural = 'danh sach huy hieu'

    def __str__(self):
        return f'{self.title} ({self.get_rarity_display()})'


class GoldenHourChallenge(models.Model):
    """Thu thach gio vang tai dia diem."""

    destination_id = models.CharField('Ma dia diem', max_length=60)
    title = models.CharField('Ten thu thach gio vang', max_length=100)
    description = models.TextField('Mo ta su kien gio vang', blank=True)
    days_of_week = models.JSONField('Cac thu trong tuan (0=T2, 6=CN)', default=list, help_text='Vi du: [4, 5, 6] cho T6, T7, CN')
    start_time = models.TimeField('Gio bat dau')
    end_time = models.TimeField('Gio ket thuc')
    bonus_coins = models.PositiveIntegerField('Xu thuong them', default=20)
    multiplier = models.FloatField('He so nhan thuong', default=1.5)
    latitude = models.FloatField('Vi do trung tam', default=16.061)
    longitude = models.FloatField('Kinh do trung tam', default=108.227)
    radius_meters = models.PositiveIntegerField('Ban kinh hop le (m)', default=120)
    is_active = models.BooleanField('Kich hoat', default=True)

    class Meta:
        ordering = ['destination_id', 'start_time']
        verbose_name = 'thu thach gio vang'
        verbose_name_plural = 'cac thu thach gio vang'

    def __str__(self):
        return f'{self.title} ({self.destination_id}: {self.start_time}-{self.end_time})'


class PartnerVoucher(models.Model):
    """Voucher uu dai tu doi tac / quan am thuc."""

    code_prefix = models.CharField('Tien to ma voucher', max_length=20, default='DANA', help_text='Vi du: MIQUANG, BANHTRANG')
    partner_name = models.CharField('Ten doi tac / Quan', max_length=120, help_text='Ghi ro (Mau) neu la du lieu thu nghiem')
    destination_id = models.CharField('Ma dia diem / Quan lien ket', max_length=60, blank=True)
    title = models.CharField('Tieu de uu dai', max_length=150, help_text='Vi du: Giam 20% to dac biet hoac Tang ly tra da')
    description = models.TextField('Chi tiet dieu kien su dung', blank=True)
    coin_cost = models.PositiveIntegerField('Gia doi (xu)', default=30)
    total_quantity = models.PositiveIntegerField('Tong so luot phat hanh', default=50)
    remaining_quantity = models.PositiveIntegerField('So luot con lai', default=50)
    expires_at = models.DateField('Han dung voucher')
    is_sample = models.BooleanField('Du lieu mau', default=True, help_text='Danh dau neu la uu dai thu nghiem chua ky ket hop tac thuc te')
    is_active = models.BooleanField('Kich hoat', default=True)

    class Meta:
        ordering = ['-id']
        verbose_name = 'voucher doi tac'
        verbose_name_plural = 'cac voucher doi tac'

    def __str__(self):
        sample_tag = ' [MAU]' if self.is_sample else ''
        return f'{self.partner_name}: {self.title} ({self.coin_cost} xu){sample_tag}'


class UserVoucherRedemption(models.Model):
    """Ma voucher dung mot lan nguoi choi da doi bang xu."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='redeemed_vouchers')
    voucher = models.ForeignKey(PartnerVoucher, on_delete=models.CASCADE, related_name='redemptions')
    redemption_code = models.CharField('Ma dung mot lan', max_length=40, unique=True)
    coin_spent = models.PositiveIntegerField('So xu da tru')
    redeemed_at_ms = models.BigIntegerField('Thoi diem doi (ms)')
    is_used = models.BooleanField('Da su dung tai quan', default=False)

    class Meta:
        ordering = ['-redeemed_at_ms']
        verbose_name = 'luot doi voucher'
        verbose_name_plural = 'lich su doi voucher'

    def __str__(self):
        return f'{self.user.username} · {self.voucher.partner_name} · {self.redemption_code}'


class FriendInvite(models.Model):
    """Loi moi ket ban bang ma moi."""

    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_friend_invites')
    invite_code = models.CharField('Ma moi ket ban', max_length=20, unique=True)
    friend = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='accepted_friend_invites')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'loi moi ket ban'
        verbose_name_plural = 'cac loi moi ket ban'


class PlayerGroup(models.Model):
    """Nhom ban be kham pha."""

    name = models.CharField('Ten nhom', max_length=100)
    code = models.CharField('Ma tham gia nhom', max_length=20, unique=True)
    leader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='led_groups')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'nhom ban be'
        verbose_name_plural = 'cac nhom ban be'

    def __str__(self):
        return f'{self.name} (Ma: {self.code})'


class GroupMembership(models.Model):
    """Thanh vien trong nhom ban be."""

    group = models.ForeignKey(PlayerGroup, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_memberships')
    opt_in_leaderboard = models.BooleanField('Tham gia bang xep hang nhom', default=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['group', 'user'], name='unique_group_member')]
        ordering = ['joined_at']
        verbose_name = 'thanh vien nhom'
        verbose_name_plural = 'cac thanh vien nhom'

    def __str__(self):
        return f'{self.user.username} -> {self.group.name}'


class CoCheckinRecord(models.Model):
    """Ghi nhan check-in cung nhau cua nhom ban be."""

    group = models.ForeignKey(PlayerGroup, on_delete=models.CASCADE, null=True, blank=True, related_name='cocheckins')
    destination_id = models.CharField('Ma dia diem', max_length=60)
    date_key = models.CharField('Ngay (YYYY-MM-DD)', max_length=10)
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='cocheckin_records')
    bonus_coins = models.PositiveIntegerField('Xu thuong di cung nhau', default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'luot check-in cung nhau'
        verbose_name_plural = 'lich su check-in cung nhau'


def make_quest_slug(title, exclude_pk=None):
    base = slugify((title or '').replace('đ', 'd').replace('Đ', 'D'))[:88] or 'quest'
    slug, number = base, 2
    queryset = Quest.objects.exclude(pk=exclude_pk) if exclude_pk else Quest.objects.all()
    while queryset.filter(slug=slug).exists():
        suffix = f'-{number}'
        slug = f'{base[:100 - len(suffix)]}{suffix}'
        number += 1
    return slug


def make_checkpoint_id(quest, title, exclude_pk=None):
    base = slugify((title or '').replace('đ', 'd').replace('Đ', 'D'))[:88] or 'chang'
    cid, number = base, 2
    queryset = QuestCheckpoint.objects.filter(quest=quest)
    if exclude_pk:
        queryset = queryset.exclude(pk=exclude_pk)
    while queryset.filter(checkpoint_id=cid).exists():
        suffix = f'-{number}'
        cid = f'{base[:100 - len(suffix)]}{suffix}'
        number += 1
    return cid


class Quest(models.Model):
    """Một hành trình cốt truyện (Quest) chứa các chặng câu hỏi và đáp án."""

    slug = models.SlugField(
        'Mã Quest', max_length=100, unique=True, blank=True,
        help_text='Trùng mã địa điểm nếu gắn với một địa điểm (vd: cau-rong, due-dau-an-50-nam). Không nên đổi sau khi đã có người chơi.')
    title = models.CharField('Tên Quest', max_length=180)
    summary = models.TextField('Tóm tắt cốt truyện', blank=True)
    city = models.CharField('Thành phố', max_length=80, default='Đà Nẵng')
    area = models.CharField('Khu vực / Điểm bắt đầu', max_length=200, blank=True)
    place = models.ForeignKey(
        'pixels.Place', verbose_name='Địa điểm liên kết trên bản đồ',
        null=True, blank=True, on_delete=models.SET_NULL, related_name='quests')
    start_latitude = models.FloatField('Vĩ độ điểm bắt đầu', null=True, blank=True, help_text='Để trống = lấy tọa độ từ địa điểm liên kết.')
    start_longitude = models.FloatField('Kinh độ điểm bắt đầu', null=True, blank=True)
    estimated_minutes = models.PositiveIntegerField('Thời lượng dự kiến (phút)', default=15)
    catalog_version = models.PositiveIntegerField('Phiên bản bộ câu hỏi', default=1)
    safety_note = models.TextField('Lưu ý an toàn', blank=True)
    ending = models.TextField('Lời kết sau khi hoàn thành', blank=True)
    next_quest_slug = models.CharField('Mã Quest gợi ý tiếp theo', max_length=100, blank=True)
    order = models.PositiveIntegerField('Thứ tự hiển thị', default=0)
    is_active = models.BooleanField('Đang bật', default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'hành trình (Quest)'
        verbose_name_plural = 'các hành trình (Quest)'

    def __str__(self):
        return f'{self.title} ({self.slug})'

    def start_position(self):
        if self.start_latitude is not None and self.start_longitude is not None:
            return [self.start_latitude, self.start_longitude]
        if self.place:
            pos = self.place.position()
            if pos:
                return [pos[0], pos[1]]
        return [16.0601, 108.2236]

    def clean(self):
        super().clean()
        if (self.start_latitude is None) != (self.start_longitude is None):
            raise ValidationError('Hãy nhập cả vĩ độ và kinh độ điểm bắt đầu, hoặc để trống cả hai.')
        if self.start_latitude is not None and not (-90 <= self.start_latitude <= 90 and -180 <= self.start_longitude <= 180):
            raise ValidationError('Tọa độ điểm bắt đầu không hợp lệ.')

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_quest_slug(self.title, self.pk)
        super().save(*args, **kwargs)

    def to_catalog_dict(self):
        checkpoints = list(self.checkpoints.all().order_by('order', 'id'))
        data = {
            'id': self.slug,
            'title': self.title,
            'summary': self.summary,
            'city': self.city or 'Đà Nẵng',
            'area': self.area or (self.place.name if self.place else 'Đà Nẵng'),
            'startPosition': self.start_position(),
            'estimatedMinutes': self.estimated_minutes,
            'safetyNote': self.safety_note,
            'checkpointOrder': [cp.checkpoint_id for cp in checkpoints],
            'checkpoints': [cp.to_catalog_dict() for cp in checkpoints],
        }
        if self.catalog_version > 1:
            data['catalogVersion'] = self.catalog_version
        if self.ending:
            data['ending'] = self.ending
        if self.next_quest_slug:
            data['nextQuestId'] = self.next_quest_slug
        return data


class QuestCheckpoint(models.Model):
    """Một chặng câu hỏi, gợi ý và đáp án bên trong Quest."""

    CHALLENGE_TYPES = [
        ('text', 'Nhập đáp án (Text)'),
        ('single-choice', 'Trắc nghiệm 1 đáp án'),
        ('multi-select', 'Chọn nhiều đáp án'),
        ('ordering', 'Sắp xếp thứ tự'),
        ('matching', 'Nối cặp'),
        ('observation', 'Tự xác nhận quan sát'),
        ('photo', 'Chụp ảnh'),
    ]

    quest = models.ForeignKey(Quest, verbose_name='Quest', on_delete=models.CASCADE, related_name='checkpoints')
    checkpoint_id = models.SlugField(
        'Mã chặng / câu hỏi', max_length=100, blank=True,
        help_text='Để trống để tự tạo từ tiêu đề. Không đổi mã sau khi đã có người chơi lưu tiến độ.')
    order = models.PositiveIntegerField('Thứ tự', default=1)
    title = models.CharField('Tiêu đề chặng', max_length=160)
    story = models.TextField('Câu chuyện dẫn dắt', blank=True)
    instruction = models.TextField('Hướng dẫn người chơi', blank=True)
    place_label = models.CharField('Tên vị trí chặng', max_length=200, blank=True)
    latitude = models.FloatField('Vĩ độ riêng (tùy chọn)', null=True, blank=True)
    longitude = models.FloatField('Kinh độ riêng (tùy chọn)', null=True, blank=True)

    challenge_type = models.CharField('Loại câu hỏi', max_length=20, choices=CHALLENGE_TYPES, default='text')
    prompt = models.TextField('Nội dung câu hỏi')
    placeholder = models.CharField('Gợi ý trong ô nhập (Text)', max_length=160, blank=True)
    confirmation_label = models.CharField('Nhãn nút xác nhận (Quan sát)', max_length=160, blank=True)
    accepted_answers = models.TextField(
        'Đáp án chấp nhận (dạng Nhập chữ)', blank=True,
        help_text='Mỗi dòng là một đáp án đúng (không phân biệt hoa/thường và dấu tiếng Việt).')
    challenge_options = models.JSONField(
        'Danh sách lựa chọn / mục (JSON)', default=list, blank=True,
        help_text='Dùng cho Trắc nghiệm, Chọn nhiều, Sắp xếp (items) và Nối cặp (options). Dạng: [{"id": "...", "label": "..."}].')
    correct_answer_data = models.JSONField(
        'Cấu hình đáp án đúng (JSON)', default=dict, blank=True,
        help_text='Trắc nghiệm: {"correctOptionId": "..."} · Chọn nhiều: {"correctOptionIds": [...]} · Sắp xếp: {"correctOrder": [...]} · Nối cặp: {"pairs": [{"id": "...", "label": "...", "correctOptionId": "..."}]}.')

    hint = models.TextField('Gợi ý quan sát', blank=True)
    feedback = models.TextField('Phản hồi sau khi giải đúng', blank=True)
    reward_xp = models.PositiveIntegerField('XP thưởng', default=50)
    reward_coins = models.PositiveIntegerField('Xu thưởng', default=10)
    source_urls = models.TextField('Link nguồn tham khảo', blank=True, help_text='Mỗi dòng là một đường dẫn.')

    class Meta:
        ordering = ['quest', 'order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['quest', 'checkpoint_id'], name='unique_checkpoint_per_quest'),
        ]
        verbose_name = 'câu hỏi & đáp án Quest'
        verbose_name_plural = 'các câu hỏi & đáp án Quest'

    def __str__(self):
        return f'{self.quest.slug} · #{self.order} {self.title}'

    def accepted_answer_list(self):
        return [line.strip() for line in self.accepted_answers.splitlines() if line.strip()]

    def source_url_list(self):
        return [line.strip() for line in self.source_urls.splitlines() if line.strip()]

    def clean(self):
        super().clean()
        if (self.latitude is None) != (self.longitude is None):
            raise ValidationError('Hãy nhập cả vĩ độ và kinh độ chặng, hoặc để trống cả hai.')
        if self.latitude is not None and not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
            raise ValidationError('Tọa độ chặng không hợp lệ.')
        opts = self.challenge_options if isinstance(self.challenge_options, list) else []
        data = self.correct_answer_data if isinstance(self.correct_answer_data, dict) else {}
        if self.challenge_type == 'text' and not self.accepted_answer_list():
            raise ValidationError({'accepted_answers': 'Câu hỏi dạng Nhập chữ cần ít nhất một đáp án đúng.'})
        if self.challenge_type == 'single-choice':
            if not opts:
                raise ValidationError({'challenge_options': 'Trắc nghiệm cần danh sách lựa chọn [{"id": ..., "label": ...}].'})
            if not data.get('correctOptionId'):
                raise ValidationError({'correct_answer_data': 'Cần chỉ định {"correctOptionId": "..."}.'})
        if self.challenge_type == 'multi-select':
            if not opts or not data.get('correctOptionIds'):
                raise ValidationError({'correct_answer_data': 'Chọn nhiều cần danh sách options và {"correctOptionIds": [...]}.'})
        if self.challenge_type == 'ordering':
            if not opts or not data.get('correctOrder'):
                raise ValidationError({'correct_answer_data': 'Sắp xếp cần danh sách items và {"correctOrder": [...]}.'})
        if self.challenge_type == 'matching':
            if not opts or not data.get('pairs'):
                raise ValidationError({'correct_answer_data': 'Nối cặp cần danh sách options và {"pairs": [...]}.'})

    def save(self, *args, **kwargs):
        if not self.checkpoint_id and self.quest_id:
            self.checkpoint_id = make_checkpoint_id(self.quest, self.title, self.pk)
        super().save(*args, **kwargs)

    def human_answer_summary(self):
        """Hiển thị đáp án đúng dễ đọc bằng tiếng Việt trong Django Admin."""
        opts = self.challenge_options if isinstance(self.challenge_options, list) else []
        label_by_id = {
            item.get('id'): item.get('label', item.get('id', ''))
            for item in opts if isinstance(item, dict) and item.get('id')
        }
        data = self.correct_answer_data if isinstance(self.correct_answer_data, dict) else {}

        if self.challenge_type == 'text':
            answers = self.accepted_answer_list()
            return ' / '.join(answers) if answers else '— (chưa nhập)'
        if self.challenge_type == 'single-choice':
            cid = data.get('correctOptionId', '')
            if not cid:
                return '— (chưa chọn)'
            label = label_by_id.get(cid)
            return f'{label} ({cid})' if label and label != cid else str(cid)
        if self.challenge_type == 'multi-select':
            cids = data.get('correctOptionIds') or []
            return '; '.join(label_by_id.get(cid, str(cid)) for cid in cids) or '—'
        if self.challenge_type == 'ordering':
            order = data.get('correctOrder') or []
            return ' → '.join(label_by_id.get(oid, str(oid)) for oid in order) or '—'
        if self.challenge_type == 'matching':
            pairs = data.get('pairs') or []
            parts = []
            for pair in pairs:
                if isinstance(pair, dict):
                    left = pair.get('label', pair.get('id', ''))
                    right = label_by_id.get(pair.get('correctOptionId'), pair.get('correctOptionId', ''))
                    parts.append(f'{left} ↔ {right}')
            return ' | '.join(parts) or '—'
        if self.challenge_type == 'observation':
            return self.confirmation_label or 'Tự xác nhận quan sát'
        if self.challenge_type == 'photo':
            return 'Chụp ảnh tại chỗ'
        return '—'

    def build_challenge_dict(self):
        opts = self.challenge_options if isinstance(self.challenge_options, list) else []
        data = self.correct_answer_data if isinstance(self.correct_answer_data, dict) else {}
        if self.challenge_type == 'text':
            ch = {'type': 'text', 'prompt': self.prompt, 'acceptedAnswers': self.accepted_answer_list()}
            if self.placeholder:
                ch['placeholder'] = self.placeholder
            return ch
        if self.challenge_type == 'single-choice':
            return {'type': 'single-choice', 'prompt': self.prompt, 'options': opts, 'correctOptionId': data.get('correctOptionId', '')}
        if self.challenge_type == 'multi-select':
            return {'type': 'multi-select', 'prompt': self.prompt, 'options': opts, 'correctOptionIds': data.get('correctOptionIds', [])}
        if self.challenge_type == 'ordering':
            return {'type': 'ordering', 'prompt': self.prompt, 'items': opts, 'correctOrder': data.get('correctOrder', [])}
        if self.challenge_type == 'matching':
            return {'type': 'matching', 'prompt': self.prompt, 'pairs': data.get('pairs', []), 'options': opts}
        if self.challenge_type == 'observation':
            return {'type': 'observation', 'prompt': self.prompt, 'confirmationLabel': self.confirmation_label or 'Tôi đã hoàn thành'}
        return {'type': 'photo', 'prompt': self.prompt}

    def to_catalog_dict(self):
        item = {
            'id': self.checkpoint_id,
            'title': self.title,
            'story': self.story,
            'instruction': self.instruction,
            'placeLabel': self.place_label or self.quest.area,
            'challenge': self.build_challenge_dict(),
            'reward': {'xp': self.reward_xp, 'coins': self.reward_coins},
            'sourceUrls': self.source_url_list(),
        }
        if self.latitude is not None and self.longitude is not None:
            item['position'] = [self.latitude, self.longitude]
        if self.hint:
            item['hint'] = self.hint
        if self.feedback:
            item['feedback'] = self.feedback
        return item
