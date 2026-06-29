# adminprofile/models.py
#
# WHAT: No models of its own — the admin's user record lives in
#       CustomUser (the users app). This app only adds the profile
#       view, forms, and template on top of that existing model.

from django.db import models
