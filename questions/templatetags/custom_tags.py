# questions/templatetags/custom_tags.py
#
# WHAT: Two custom template filters, made available in any template
#       with {% load custom_tags %}.
# NOTE: Neither filter is actually used in any of this app's
#       current templates (question_list.html, question_detail.html,
#       etc.) — they may be leftover from an earlier version of a
#       template, or intended for future use.

from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    # WHAT: Looks up a value in a dictionary by key, from inside a
    #       template.
    # WHY:  Django templates don't support the normal Python
    #       dictionary[key] syntax — only dot notation
    #       (dictionary.key), which doesn't work if the key isn't a
    #       simple fixed name (e.g. a variable key, or a key with
    #       spaces/special characters). This filter works around
    #       that limitation: {{ my_dict|get_item:my_key }}
    return dictionary.get(key)


@register.filter
def wordcount(value):
    # WHAT: Counts the number of words in a piece of text.
    # HOW:  Splits the text on whitespace and counts the resulting
    #       pieces — a simple approximation of a word count, not a
    #       linguistically precise one (e.g. it would count
    #       "well-known" as one word, not two).
    return len(value.split())
