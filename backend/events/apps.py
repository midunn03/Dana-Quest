from django.apps import AppConfig
from django.conf import settings
from django.db.models.signals import post_migrate


def _auto_seed_events(sender, **kwargs):
    if not getattr(settings, 'AUTO_SYNC_CATALOG', False):
        return
    from .models import Event
    from .sync_catalog import sync_events_from_source

    if Event.objects.exists():
        return
    sync_events_from_source(include_photos=True)


class EventsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'events'
    verbose_name = 'Sự kiện'

    def ready(self):
        post_migrate.connect(_auto_seed_events, sender=self, dispatch_uid='events.auto_seed_events')
