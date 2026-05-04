from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Task, StudySession, Note, StudyStreak
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages

def home(request):
    return render(request, 'core/home.html')


def signup_view(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return redirect('signup')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('signup')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
            return redirect('signup')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name
        )
        user.save()

        messages.success(request, 'Account created successfully. Please login.')
        return redirect('login')

    return render(request, 'core/signup.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
            return redirect('login')

    return render(request, 'core/login.html')


def logout_view(request):
    logout(request)
    return redirect('home')

@login_required
def task_list(request):
    tasks = Task.objects.filter(user=request.user).order_by('is_completed', '-created_at')
    return render(request, 'core/task_list.html', {'tasks': tasks})


@login_required
def add_task(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        priority = request.POST.get('priority')
        due_date = request.POST.get('due_date')

        Task.objects.create(
            user=request.user,
            title=title,
            description=description,
            priority=priority,
            due_date=due_date if due_date else None
        )

        return redirect('task_list')

    return render(request, 'core/add_task.html')


@login_required
def complete_task(request, task_id):
    task = Task.objects.get(id=task_id, user=request.user)
    task.is_completed = not task.is_completed
    task.save()
    return redirect('task_list')


@login_required
def delete_task(request, task_id):
    task = Task.objects.get(id=task_id, user=request.user)
    task.delete()
    return redirect('task_list')

@login_required
def dashboard(request):
    tasks = Task.objects.filter(user=request.user)
    sessions = StudySession.objects.filter(user=request.user)

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(is_completed=True).count()
    pending_tasks = tasks.filter(is_completed=False).count()

    total_minutes = sum(session.duration_minutes for session in sessions)
    study_hours = round(total_minutes / 60, 1)

    # 📊 Chart Data (last 7 sessions)
    recent_sessions = sessions.order_by('-created_at')[:7]
    recent_sessions = list(reversed(recent_sessions))

    chart_labels = [s.created_at.strftime("%d %b") for s in recent_sessions]
    chart_data = [s.duration_minutes for s in recent_sessions]

    context = {
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'pending_tasks': pending_tasks,
        'study_hours': study_hours,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
    }

    return render(request, 'core/dashboard.html', context)

@login_required
def pomodoro(request):
    return render(request, 'core/pomodoro.html')

@login_required
def save_session(request):
    if request.method == 'POST':
        duration = request.POST.get('duration')
        session_type = request.POST.get('session_type')

        StudySession.objects.create(
            user=request.user,
            duration_minutes=duration,
            session_type=session_type
        )

        return JsonResponse({'status': 'success'})

    return JsonResponse({'status': 'failed'})

@login_required
def note_list(request):
    notes = Note.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'core/note_list.html', {'notes': notes})


@login_required
def add_note(request):
    if request.method == 'POST':
        subject = request.POST.get('subject')
        title = request.POST.get('title')
        content = request.POST.get('content')

        Note.objects.create(
            user=request.user,
            subject=subject,
            title=title,
            content=content
        )

        return redirect('note_list')

    return render(request, 'core/add_note.html')


@login_required
def edit_note(request, note_id):
    note = Note.objects.get(id=note_id, user=request.user)

    if request.method == 'POST':
        note.subject = request.POST.get('subject')
        note.title = request.POST.get('title')
        note.content = request.POST.get('content')
        note.save()

        return redirect('note_list')

    return render(request, 'core/edit_note.html', {'note': note})


@login_required
def delete_note(request, note_id):
    note = Note.objects.get(id=note_id, user=request.user)
    note.delete()
    return redirect('note_list')

@login_required
def profile(request):
    tasks = Task.objects.filter(user=request.user)
    sessions = StudySession.objects.filter(user=request.user)

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(is_completed=True).count()
    pending_tasks = tasks.filter(is_completed=False).count()

    total_minutes = sum(session.duration_minutes for session in sessions)
    study_hours = round(total_minutes / 60, 1)

    streak = StudyStreak.objects.filter(user=request.user).first()
    current_streak = streak.current_streak if streak else 0

    context = {
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'pending_tasks': pending_tasks,
        'study_hours': study_hours,
        'current_streak': current_streak,
    }

    return render(request, 'core/profile.html', context)

@login_required
def study_report(request):
    tasks = Task.objects.filter(user=request.user)
    sessions = StudySession.objects.filter(user=request.user).order_by('-created_at')[:10]
    notes = Note.objects.filter(user=request.user).order_by('-created_at')[:5]

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(is_completed=True).count()
    pending_tasks = tasks.filter(is_completed=False).count()

    total_minutes = sum(session.duration_minutes for session in StudySession.objects.filter(user=request.user))
    study_hours = round(total_minutes / 60, 1)

    streak = StudyStreak.objects.filter(user=request.user).first()
    current_streak = streak.current_streak if streak else 0

    context = {
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'pending_tasks': pending_tasks,
        'study_hours': study_hours,
        'current_streak': current_streak,
        'sessions': sessions,
        'notes': notes,
    }

    return render(request, 'core/study_report.html', context)