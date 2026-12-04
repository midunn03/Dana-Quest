from django.apps import AppConfig
from django.conf import settings
from django.db.models.signals import post_migrate


def _auto_seed_places(sender, **kwargs):
    if not getattr(settings, 'AUTO_SYNC_CATALOG', False):
        return
    from .models import Place
    from .sync_catalog import sync_places_from_source

    if Place.objects.exists():
        return
    sync_places_from_source(include_photos=True)


class PixelsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'pixels'
    verbose_name = 'Đồ họa pixel'

    def ready(self):
        post_migrate.connect(_auto_seed_places, sender=self, dispatch_uid='pixels.auto_seed_places')
