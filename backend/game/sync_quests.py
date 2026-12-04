"""Đồng bộ toàn bộ Quest, câu hỏi, gợi ý và đáp án từ src/data/questCatalog.json vào Django.

Chỉ điền vào ô còn TRỐNG để không ghi đè các chỉnh sửa của admin.
"""
import json
from pathlib import Path

from django.conf import settings

from pixels.models import Place
from .models import Quest, QuestCheckpoint


def _project_root():
    return Path(settings.BASE_DIR).parent


def _load_quest_catalog():
    path = Path(getattr(settings, 'QUEST_CATALOG_JSON', _project_root() / 'src' / 'data' / 'questCatalog.json'))
    if not path.exists():
        return []
    with open(path, encoding='utf-8') as handle:
        data = json.load(handle)
    return data if isinstance(data, list) else []


def _extract_challenge_fields(challenge):
    ctype = challenge.get('type') or 'text'
    prompt = challenge.get('prompt', '')
    placeholder = challenge.get('placeholder', '')
    confirmation_label = challenge.get('confirmationLabel', '')
    accepted_answers = ''
    challenge_options = []
    correct_answer_data = {}

    if ctype == 'text':
        accepted_answers = '\n'.join(str(v) for v in challenge.get('acceptedAnswers') or [] if str(v).strip())
    elif ctype == 'single-choice':
        challenge_options = list(challenge.get('options') or [])
        correct_answer_data = {'correctOptionId': challenge.get('correctOptionId', '')}
    elif ctype == 'multi-select':
        challenge_options = list(challenge.get('options') or [])
        correct_answer_data = {'correctOptionIds': list(challenge.get('correctOptionIds') or [])}
    elif ctype == 'ordering':
        challenge_options = list(challenge.get('items') or [])
        correct_answer_data = {'correctOrder': list(challenge.get('correctOrder') or [])}
    elif ctype == 'matching':
        challenge_options = list(challenge.get('options') or [])
        correct_answer_data = {'pairs': list(challenge.get('pairs') or [])}

    return {
        'challenge_type': ctype,
        'prompt': prompt,
        'placeholder': placeholder[:160],
        'confirmation_label': confirmation_label[:160],
        'accepted_answers': accepted_answers,
        'challenge_options': challenge_options,
        'correct_answer_data': correct_answer_data,
    }


def sync_quests_from_source():
    """Nhập tất cả Quest và câu hỏi/đáp án từ src/data/questCatalog.json vào Django.

    Trả về tuple (quests_created, quests_filled, checkpoints_created, checkpoints_filled).
    """
    records = _load_quest_catalog()
    q_created = q_filled = cp_created = cp_filled = 0

    for q_index, record in enumerate(records, start=1):
        if not isinstance(record, dict) or not record.get('id') or not record.get('title'):
            continue
        slug = record['id']
        place = Place.objects.filter(slug=slug).first()
        start_pos = record.get('startPosition') or [None, None]
        lat = start_pos[0] if len(start_pos) >= 2 else None
        lng = start_pos[1] if len(start_pos) >= 2 else None

        q_defaults = {
            'title': record['title'][:180],
            'summary': record.get('summary', ''),
            'city': (record.get('city') or 'Đà Nẵng')[:80],
            'area': (record.get('area') or '')[:200],
            'place': place,
            'start_latitude': lat,
            'start_longitude': lng,
            'estimated_minutes': int(record.get('estimatedMinutes') or 15),
            'catalog_version': int(record.get('catalogVersion') or 1),
            'safety_note': record.get('safetyNote', ''),
            'ending': record.get('ending', ''),
            'next_quest_slug': (record.get('nextQuestId') or '')[:100],
            'order': q_index,
            'is_active': True,
        }

        quest, is_new = Quest.objects.get_or_create(slug=slug, defaults=q_defaults)
        if is_new:
            q_created += 1
        else:
            changed = False
            for field in ('summary', 'area', 'safety_note', 'ending', 'next_quest_slug'):
                if getattr(quest, field) in (None, '') and q_defaults[field] not in (None, ''):
                    setattr(quest, field, q_defaults[field])
                    changed = True
            if quest.place is None and place is not None:
                quest.place = place
                changed = True
            if quest.start_latitude is None and lat is not None and lng is not None:
                quest.start_latitude = lat
                quest.start_longitude = lng
                changed = True
            if changed:
                quest.save()
                q_filled += 1

        for cp_index, cp in enumerate(record.get('checkpoints') or [], start=1):
            if not isinstance(cp, dict) or not cp.get('id'):
                continue
            ch_fields = _extract_challenge_fields(cp.get('challenge') or {})
            reward = cp.get('reward') or {}
            pos = cp.get('position') or [None, None]
            cp_defaults = {
                'order': cp_index,
                'title': (cp.get('title') or cp['id'])[:160],
                'story': cp.get('story', ''),
                'instruction': cp.get('instruction', ''),
                'place_label': (cp.get('placeLabel') or '')[:200],
                'latitude': pos[0] if len(pos) >= 2 else None,
                'longitude': pos[1] if len(pos) >= 2 else None,
                **ch_fields,
                'hint': cp.get('hint', ''),
                'feedback': cp.get('feedback', ''),
                'reward_xp': int(reward.get('xp') or 0),
                'reward_coins': int(reward.get('coins') or 0),
                'source_urls': '\n'.join(str(u) for u in (cp.get('sourceUrls') or []) if str(u).strip()),
            }
            cp_obj, cp_is_new = QuestCheckpoint.objects.get_or_create(
                quest=quest,
                checkpoint_id=cp['id'],
                defaults=cp_defaults,
            )
            if cp_is_new:
                cp_created += 1
            else:
                cp_changed = False
                for field in ('story', 'instruction', 'place_label', 'hint', 'feedback', 'source_urls', 'placeholder', 'confirmation_label', 'accepted_answers'):
                    if getattr(cp_obj, field) in (None, '') and cp_defaults[field] not in (None, ''):
                        setattr(cp_obj, field, cp_defaults[field])
                        cp_changed = True
                if not cp_obj.challenge_options and cp_defaults['challenge_options']:
                    cp_obj.challenge_options = cp_defaults['challenge_options']
                    cp_changed = True
                if not cp_obj.correct_answer_data and cp_defaults['correct_answer_data']:
                    cp_obj.correct_answer_data = cp_defaults['correct_answer_data']
                    cp_changed = True
                if cp_changed:
                    cp_obj.save()
                    cp_filled += 1

    return q_created, q_filled, cp_created, cp_filled
