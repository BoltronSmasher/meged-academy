# users/views.py
#
# WHAT: Five view functions covering account creation, login,
#       logout, role-based redirection, and the profile management page.

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count

from .forms import CustomUserCreationForm, ProfileImageForm, CustomPasswordChangeForm, ProfileEditForm
from attendance.models import Attendance
from quiz.models import QuizAttempt
from questions.models import Question, Answer


# Role-based redirection after login
#
# WHAT: A single landing point after any successful login —
#       decides where to actually send the user based on their role.
# WHY:  Having one shared redirect target (used by both login and
#       register) means the "where does a logged-in user belong"
#       logic lives in exactly one place, rather than being
#       duplicated in every view that logs someone in.
@login_required
def role_redirect_view(request):
    if request.user.role == 'admin':
        return redirect('adminpanel:admin_dashboard')
    else:
        return redirect('student_dashboard')


# REGISTER VIEW
#
# WHAT: Displays and processes the student signup form.
# HOW:  Already-logged-in visitors are redirected away immediately
#       — there's no reason to show the signup form to someone who
#       already has an account and is signed in.
# NOTE: If a student picks the 'admin' role at signup, is_staff is
#       set to True automatically. This form is intended for
#       students in practice (see login()'s admin-blocking check
#       below), but the model and form technically support either role.
def register(request):
    if request.user.is_authenticated:
        return redirect('role_redirect')

    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            # WHY: commit=False creates the CustomUser object in
            # memory first so first_name/last_name (and the
            # is_staff flag below) can be set before the actual
            # database write happens in user.save().
            user = form.save(commit=False)
            user.first_name = form.cleaned_data['first_name']
            user.last_name  = form.cleaned_data['last_name']
            if user.role == 'admin':
                user.is_staff = True
            user.save()
            login(request, user)
            messages.success(request, "Account created successfully!")
            return redirect('role_redirect')
        else:
            messages.error(request, "There was an error in your signup form. Please fix it.")
    else:
        form = CustomUserCreationForm()
    return render(request, "users/register.html", {'form': form})


# LOGIN VIEW
#
# WHAT: Displays and processes the student login form.
# WHY:  if user.is_staff blocks staff/admin accounts from logging
#       in through this student-facing form, even with correct
#       credentials — admins are expected to use a separate
#       administrator login page instead, keeping the two login
#       flows (and their post-login destinations) clearly separated.
def user_login(request):
    if request.user.is_authenticated:
        return redirect('role_redirect')

    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_staff:
                messages.error(request, "Admin accounts must sign in via the administrator login page.")
            else:
                login(request, user)
                messages.success(request, "Login successful.")
                return redirect('role_redirect')
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, "users/login.html")


# LOGOUT VIEW
@login_required
def user_logout(request):
    logout(request)
    return redirect('login')


# === PROFILE VIEW (AJAX + inline forms) ===
#
# WHAT: One view handling the entire profile page — four separate
#       inline forms (edit info, profile picture, remove picture,
#       change password), each submitted independently, plus
#       displaying the student's attendance/quiz/question stats.
# HOW:  Each form section in profile.html submits to this same URL
#       with its own hidden marker field (e.g.
#       <input type="hidden" name="edit_profile" value="1">).
#       Checking 'edit_profile' in request.POST is how this single
#       view tells which of the four forms was actually submitted.
# WHY:  Both a normal page reload AND a JavaScript/AJAX submission
#       are supported side by side — request.headers.get('x-requested-with')
#       == 'XMLHttpRequest' detects which one this request is, and
#       responds accordingly: JsonResponse for AJAX (so profile.js
#       can update the page without a reload), or messages.success +
#       redirect for a normal form submission (the standard
#       Post/Redirect/Get pattern, which avoids a duplicate
#       resubmission if the page is refreshed).
@login_required
def profile_view(request):
    user = request.user
    image_form    = ProfileImageForm(instance=user)
    password_form = CustomPasswordChangeForm(user)
    edit_form     = ProfileEditForm(instance=user)

    if request.method == 'POST':
        # --- Edit Profile Info (name + email) ---
        if 'edit_profile' in request.POST:
            edit_form = ProfileEditForm(request.POST, instance=user)
            if edit_form.is_valid():
                edit_form.save()
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'success': True, 'message': 'Profile updated successfully!'})
                messages.success(request, '✅ Profile updated successfully!')
                return redirect('profile')
            else:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    errors = [f"{', '.join(errlist)}" for errlist in edit_form.errors.values()]
                    return JsonResponse({'success': False, 'error': ' '.join(errors)})
                messages.error(request, '❌ Error updating profile.')

        # --- Profile Image Update ---
        # WHY: Checked with 'update_image' in request.POST OR
        # 'profile_image' in request.FILES — this covers both the
        # normal case (the hidden marker field is present) and a
        # defensive fallback (a file was actually attached even if
        # the marker were somehow missing).
        elif 'update_image' in request.POST or 'profile_image' in request.FILES:
            image_form = ProfileImageForm(request.POST, request.FILES, instance=user)
            if image_form.is_valid():
                image_form.save()
                profile_url = user.profile_image.url if getattr(user, 'profile_image', None) else ''
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'success': True, 'message': 'Profile picture updated successfully!', 'profile_url': profile_url})
                messages.success(request, '✅ Profile picture updated successfully!')
                return redirect('profile')
            else:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'error': 'Invalid image. Please try another file.'})
                messages.error(request, '❌ Image must be less than 2mb.')

        # --- Remove Profile Picture ---
        elif 'remove_image' in request.POST:
            if user.profile_image:
                # WHY: .delete(save=True) removes both the actual
                # file from disk/storage AND saves the model with
                # profile_image cleared, in one call — without
                # save=True, the database row would still reference
                # a file that no longer exists.
                user.profile_image.delete(save=True)
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Profile picture removed.', 'profile_url': ''})
            messages.success(request, '🗑️ Profile picture removed successfully!')
            return redirect('profile')

        # --- Password Change ---
        elif 'change_password' in request.POST:
            password_form = CustomPasswordChangeForm(user, request.POST)
            if password_form.is_valid():
                password_form.save()
                # WHY: update_session_auth_hash is required here —
                # changing a password normally invalidates the
                # current session (as a security measure, in case
                # the change was made by an attacker), which would
                # otherwise log the student out immediately after
                # they changed their own password. This call keeps
                # them logged in through the change.
                update_session_auth_hash(request, user)
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    return JsonResponse({'success': True})
                messages.success(request, '🔒 Password changed successfully!')
                return redirect('profile')
            else:
                if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                    errors = [f"{field}: {', '.join(errlist)}" for field, errlist in password_form.errors.items()]
                    return JsonResponse({'success': False, 'error': " ".join(errors) or 'Invalid password input.'})
                messages.error(request, '❌ Password change failed. Please check your entries.')

    # --- GET Request / Render Template ---
    # WHAT: The data shown on the profile page's stats and history
    #       sections — attendance count, quiz attempts, and
    #       questions asked (with each question's answer count
    #       pre-calculated via annotate, avoiding a separate query
    #       per question in the template).
    attendance_records = Attendance.objects.filter(user=user)
    total_attendance = attendance_records.count()
    last_attended = attendance_records.first().date if attendance_records.exists() else None
    quiz_attempts = QuizAttempt.objects.filter(user=user).order_by('-attempted_at')
    questions = Question.objects.filter(author=user).annotate(answer_count=Count('answers'))

    return render(request, 'users/profile.html', {
        'image_form':       image_form,
        'password_form':    password_form,
        'edit_form':        edit_form,
        'attendance_count': total_attendance,
        'last_attended':    last_attended,
        'quiz_attempts':    quiz_attempts,
        'questions':        questions,
    })
