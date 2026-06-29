# assignments/management/commands/fix_assignment_posted_by.py
#
# WHAT: A one-time data repair command — backfills posted_by on
#       any assignment where it is currently NULL.
# HOW:  Migration 0002_assignment_posted_by was added on 2026-04-03,
#       but every assignment created BEFORE that migration ran has
#       posted_by = NULL, since the field didn't exist yet when
#       those rows were created.
# WHY:  This NULL value is why the instructor name doesn't show on
#       assignment cards ({% if a.posted_by %} evaluates to False)
#       and why the instructor filter returns 0 results for those
#       assignments (it's filtering against a value that isn't set).
# NOTE: Run once with: python manage.py fix_assignment_posted_by
#       To assign a specific user instead of the default superuser:
#       python manage.py fix_assignment_posted_by --username batman

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model

from assignments.models import Assignment

User = get_user_model()


class Command(BaseCommand):
    help = 'Backfill posted_by on assignments where it is NULL'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default=None,
            help='Username to assign as posted_by (defaults to first superuser)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without saving',
        )

    def handle(self, *args, **options):
        username = options['username']
        dry_run  = options['dry_run']

        # WHAT: Decides which user account to assign as posted_by.
        # HOW:  If --username was given, look that user up directly.
        #       Otherwise, fall back to the first superuser, or the
        #       first staff user if there's no superuser.
        if username:
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                raise CommandError(f'User "{username}" does not exist.')
        else:
            user = (
                User.objects.filter(is_superuser=True).first() or
                User.objects.filter(is_staff=True).first()
            )
            if not user:
                raise CommandError(
                    'No superuser or staff user found. '
                    'Pass --username <username> explicitly.'
                )

        # WHAT: Finds every assignment still missing a posted_by value.
        null_qs = Assignment.objects.filter(posted_by__isnull=True)
        count   = null_qs.count()

        if count == 0:
            self.stdout.write(self.style.SUCCESS(
                '✓ All assignments already have posted_by set. Nothing to do.'
            ))
            return

        self.stdout.write(
            f'Found {count} assignment(s) with posted_by = NULL.\n'
            f'Will assign: {user.username} (pk={user.pk})\n'
        )

        if dry_run:
            # WHY: Lets the command be run safely first, to see
            # exactly which assignments would change, before
            # anything is actually saved to the database.
            self.stdout.write(self.style.WARNING('DRY RUN — no changes saved.'))
            for a in null_qs:
                self.stdout.write(f'  Would update: [{a.pk}] {a.title}')
            return

        # WHAT: Applies the fix — sets posted_by on every matching row.
        updated = null_qs.update(posted_by=user)

        self.stdout.write(self.style.SUCCESS(
            f'✓ Updated {updated} assignment(s). posted_by is now set to "{user.username}".'
        ))
        self.stdout.write(
            '\nThe instructor filter and name display will now work correctly.\n'
            'If you need to assign different instructors to individual assignments,\n'
            'do so via the admin panel (Admin → Assignments → Edit each one).'
        )
