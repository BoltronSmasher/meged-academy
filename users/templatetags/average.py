# users/templatetags/average.py
#
# WHAT: A custom template filter that calculates the average value
#       of a given field across a queryset, made available in any
#       template with {% load average %}.
# NOTE: Not currently used in any of this app's templates
#       (profile.html calculates its own "Last Score" stat directly
#       from quiz_attempts.first, not via an average) — may be
#       intended for a future "average quiz score" stat, or leftover
#       from an earlier version of the profile page.

from django import template

register = template.Library()


@register.filter
def average(queryset, field_name):
    # WHAT: Computes the average of one named field across every
    #       object in a queryset — usable in a template like
    #       {{ quiz_attempts|average:"score" }}.
    # HOW:  getattr(obj, field_name, 0) reads that one field off
    #       each object dynamically by name, since Django templates
    #       can't be told a hardcoded field name like obj.score —
    #       the field name itself is a variable passed into the filter.
    # WHY:  "if values else 0" guards against a division by zero —
    #       an empty queryset (e.g. a student with no quiz attempts
    #       yet) would otherwise crash this filter instead of simply
    #       showing 0.
    values = [getattr(obj, field_name, 0) for obj in queryset]
    return sum(values) / len(values) if values else 0
