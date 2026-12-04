from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from game import quest_rules
from game.models import Quest, QuestCheckpoint


class QuestCatalogAdminTests(TestCase):
    def test_seed_quests_syncs_all_questions_and_preserves_admin_edits(self):
        empty = self.client.get('/api/game/quests')
        self.assertEqual(empty.status_code, 200)
        self.assertFalse(empty.json()['managed'])
        self.assertEqual(empty.json()['quests'], [])

        call_command('seed_quests')
        self.assertEqual(Quest.objects.count(), 16)
        self.assertEqual(QuestCheckpoint.objects.count(), 35)

        cp = QuestCheckpoint.objects.get(quest__slug='due-dau-an-50-nam', checkpoint_id='cong-71')
        self.assertIn('71', cp.human_answer_summary())

        # Admin edits an answer and re-runs seed_quests: edit is preserved
        cp.accepted_answers = '71\nso 71\ncong 71 due'
        cp.save()
        call_command('seed_quests')
        cp.refresh_from_db()
        self.assertIn('cong 71 due', cp.accepted_answer_list())

        # Django grader immediately accepts the newly added admin answer
        state = quest_rules.fresh()
        state = quest_rules.update_run(state, {'type': 'start', 'questId': 'due-dau-an-50-nam'})
        state = quest_rules.update_run(state, {'type': 'confirm-arrival', 'questId': 'due-dau-an-50-nam'})
        state = quest_rules.update_run(state, {'type': 'continue-story', 'questId': 'due-dau-an-50-nam'})
        state = quest_rules.update_run(
            state,
            {'type': 'complete-checkpoint', 'questId': 'due-dau-an-50-nam', 'checkpointId': 'cong-71', 'answer': 'Cổng 71 DUE'},
        )
        self.assertEqual(state['quests']['due-dau-an-50-nam']['completedCheckpointIds'], ['cong-71'])

        # Public API reflects newly added and disabled quests
        Quest.objects.filter(slug='bai-bien-nam-o').update(is_active=False)
        res = self.client.get('/api/game/quests')
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        self.assertTrue(payload['managed'])
        ids = {q['id'] for q in payload['quests']}
        self.assertIn('due-dau-an-50-nam', ids)
        self.assertNotIn('bai-bien-nam-o', ids)

    def test_quest_and_checkpoint_admin_views_are_accessible_to_staff(self):
        call_command('seed_quests')
        staff = get_user_model().objects.create_superuser(username='quest-editor', password='synthetic-only')
        self.client.force_login(staff)
        self.assertTrue(admin.site.is_registered(Quest))
        self.assertTrue(admin.site.is_registered(QuestCheckpoint))
        r1 = self.client.get('/admin/game/quest/')
        self.assertEqual(r1.status_code, 200)
        r2 = self.client.get('/admin/game/questcheckpoint/')
        self.assertEqual(r2.status_code, 200)
        self.assertContains(r2, '71 / số 71 / so 71')
