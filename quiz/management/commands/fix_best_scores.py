# quiz/management/commands/fix_best_scores.py
#
# WHAT: A one-time data repair command — recalculates every
#       student's is_best flag from scratch, across every quiz.
# WHY:  Needed when the "best attempt" rule itself changes (e.g.
#       the BEST_SCORE_THRESHOLD in views.py was introduced or
#       changed) — existing QuizAttempt rows in the database were
#       flagged under the OLD rule, so they need to be recalculated
#       under the new one. This is the same backfill pattern as
#       fix_assignment_posted_by.py in the assignments app: a
#       management command that repairs existing data after a logic change.
# NOTE: Run once with: python manage.py fix_best_scores

from django.core.management.base import BaseCommand
from quiz.models import QuizAttempt

THRESHOLD = 90


class Command(BaseCommand):
    help = 'Recalculate is_best flags — only attempts with score >= 90% qualify.'

    def handle(self, *args, **options):
        # WHAT: Clears every is_best flag in the entire table first,
        #       so nothing is left over from the old, possibly
        #       incorrect, calculation.
        cleared = QuizAttempt.objects.update(is_best=False)
        self.stdout.write(f'Cleared {cleared} is_best flags.')

        # WHAT: Finds every unique (user, quiz) combination that has
        #       at least one attempt, then re-marks the best
        #       qualifying attempt for each pair — same logic as the
        #       is_best recalculation inside take_quiz (views.py),
        #       just applied to every student and quiz at once
        #       instead of just the one attempt that was just submitted.
        pairs = QuizAttempt.objects.values('user', 'quiz').distinct()
        marked = 0

        for pair in pairs:
            best = QuizAttempt.objects.filter(
                user_id=pair['user'],
                quiz_id=pair['quiz'],
                score__gte=THRESHOLD
            ).order_by('-score', '-attempted_at').first()

            if best:
                best.is_best = True
                best.save(update_fields=['is_best'])
                marked += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Done. Marked {marked} attempt(s) as best (score >= {THRESHOLD}%).'
            )
        )
