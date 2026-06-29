# users/context_processors.py
#
# WHAT: A Django context processor — a function that automatically
#       adds extra variables to the context of EVERY template
#       rendered across the whole site, without each individual
#       view needing to pass them in manually.
# WHY:  This is what powers a small notification feed (e.g. in the
#       site's navbar/header) that needs to appear on every page a
#       logged-in student visits — without a context processor,
#       every single view across every app would need to remember
#       to calculate and pass 'student_notifications' into its own
#       render() call.
# NOTE: This must be added to TEMPLATES → OPTIONS → context_processors
#       in settings.py to actually run — simply defining this
#       function here has no effect on its own.

from django.utils import timezone
from datetime import timedelta
from questions.models import Question
from django.contrib import messages


def student_notifications(request):
    # WHAT: Builds a short list of lightweight notification
    #       messages for the currently logged-in student.
    # HOW:  Returns an empty dict {} for anyone not logged in, or
    #       logged in as a non-student (e.g. admin) — an empty dict
    #       simply means no extra variables get added to that
    #       request's templates, rather than an error.
    if not request.user.is_authenticated or request.user.role != 'student':
        return {}

    two_days_ago = timezone.now() - timedelta(days=2)

    new_messages = []

    # WHAT: Flags recently posted questions from OTHER students,
    #       so a student can see "something new happened" without
    #       visiting the Questions page directly.
    # HOW:  .exclude(author=request.user) means a student is never
    #       notified about their own question being posted — only
    #       about other people's.
    new_questions = Question.objects.filter(created_at__gte=two_days_ago).exclude(author=request.user)[:2]
    for q in new_questions:
        new_messages.append({
            'text': f"💬 A new question was asked: {q.title}",
            'id': f"new-question-{q.id}",
            'level': 'info',
        })

    # WHAT: Flags the student's OWN questions that have received
    #       at least one answer.
    # NOTE: This loops through every question this student has ever
    #       asked (not just recent ones, unlike the two_days_ago
    #       filter above) — there's no date cutoff here, so an old
    #       answered question would resurface as a notification
    #       every time this context processor runs, on every page
    #       load, for as long as the student is logged in. Worth
    #       being aware this could feel repetitive in practice,
    #       since nothing here tracks whether the student has
    #       already seen/dismissed this particular notification.
    user_questions = Question.objects.filter(author=request.user)
    for q in user_questions:
        if q.answers.exists():
            new_messages.append({
                'text': f"✅ Your question '{q.title}' has been answered.",
                'id': f"answered-question-{q.id}",
                'level': 'success',
            })

    return {
        'student_notifications': new_messages
    }
