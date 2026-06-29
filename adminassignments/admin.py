# from django.contrib import admin
# from .models import Assignment, Submission


# @admin.register(Assignment)
# class AssignmentAdmin(admin.ModelAdmin):
#     list_display = ("title", "subject", "assignment_type", "due_date", "created_by", "created_at")
#     list_filter = ("subject", "assignment_type", "due_date")
#     search_fields = ("title", "description")


# @admin.register(Submission)
# class SubmissionAdmin(admin.ModelAdmin):
#     list_display = ("assignment", "student", "submitted_at", "graded", "grade")
#     list_filter = ("graded", "submitted_at")
#     search_fields = ("assignment__title", "student__username")
