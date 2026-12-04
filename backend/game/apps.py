from django.apps import AppConfig
from django.conf import settings
from django.db.models.signals import post_migrate


def _auto_seed_quests(sender, **kwargs):
    if not getattr(settings, 'AUTO_SYNC_CATALOG', False):
        return
    from .models import Quest
    from .sync_quests import sync_quests_from_source

    if Quest.objects.exists():
        return
    sync_quests_from_source()


class GameConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'game'
    verbose_name = 'Tiến độ trò chơi'

    def ready(self):
        post_migrate.connect(_auto_seed_quests, sender=self, dispatch_uid='game.auto_seed_quests')
