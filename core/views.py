from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from courses.models import Course, Branch, Enrollment, Lecture, Quiz, QuizAttempt, Question, Choice

User = get_user_model()

def is_staff(user):
    return user.is_staff

def home(request):
    return render(request, 'core/home.html')

# ========================================
# Dashboard Views
# ========================================

@login_required
@user_passes_test(is_staff)
def dashboard(request):
    """الصفحة الرئيسية للوحة التحكم"""
    context = {
        'total_students': User.objects.filter(is_staff=False).count(),
        'total_courses': Course.objects.count(),
        'total_lectures': Lecture.objects.count(),
        'total_enrollments': Enrollment.objects.filter(is_active=True).count(),
        'total_quizzes': Quiz.objects.count(),
        'total_attempts': QuizAttempt.objects.count(),
        'recent_users': User.objects.filter(is_staff=False).order_by('-date_joined')[:5],
        'recent_attempts': QuizAttempt.objects.select_related('student', 'quiz').order_by('-date_taken')[:10],
    }
    return render(request, 'core/dashboard/index.html', context)

@login_required
@user_passes_test(is_staff)
def dashboard_courses(request):
    """إدارة الكورسات"""
    courses = Course.objects.prefetch_related('branches').all()
    
    # البحث
    search = request.GET.get('search', '')
    if search:
        courses = courses.filter(title__icontains=search)
    
    # إضافة كورس جديد
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add':
            title = request.POST.get('title')
            course_type = request.POST.get('course_type')
            if title:
                Course.objects.create(title=title, course_type=course_type)
                messages.success(request, f'تم إضافة الكورس "{title}" بنجاح')
                return redirect('dashboard_courses')
        
        elif action == 'delete':
            course_id = request.POST.get('course_id')
            course = get_object_or_404(Course, id=course_id)
            course.delete()
            messages.success(request, 'تم حذف الكورس بنجاح')
            return redirect('dashboard_courses')
        
        elif action == 'add_branch':
            course_id = request.POST.get('course_id')
            branch_name = request.POST.get('branch_name')
            if course_id and branch_name:
                course = get_object_or_404(Course, id=course_id)
                Branch.objects.create(course=course, name=branch_name)
                messages.success(request, f'تم إضافة الفرع "{branch_name}" بنجاح')
                return redirect('dashboard_courses')
    
    context = {
        'courses': courses,
        'search': search,
        'course_types': Course.TYPES,
    }
    return render(request, 'core/dashboard/courses.html', context)

@login_required
@user_passes_test(is_staff)
def dashboard_lectures(request):
    """إدارة المحاضرات"""
    lectures = Lecture.objects.select_related('branch', 'branch__course').all().order_by('-id')
    branches = Branch.objects.select_related('course').all()
    
    # البحث
    search = request.GET.get('search', '')
    if search:
        lectures = lectures.filter(Q(title__icontains=search) | Q(branch__name__icontains=search))
    
    # الفلترة بالفرع
    branch_id = request.GET.get('branch')
    if branch_id:
        lectures = lectures.filter(branch_id=branch_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add':
            title = request.POST.get('title')
            branch_id = request.POST.get('branch_id')
            video_url = request.POST.get('video_url')
            order = request.POST.get('order', 1)
            
            if title and branch_id and video_url:
                branch = get_object_or_404(Branch, id=branch_id)
                Lecture.objects.create(
                    branch=branch,
                    title=title,
                    video_url=video_url,
                    order=order
                )
                messages.success(request, f'تم إضافة المحاضرة "{title}" بنجاح')
                return redirect('dashboard_lectures')
        
        elif action == 'delete':
            lecture_id = request.POST.get('lecture_id')
            lecture = get_object_or_404(Lecture, id=lecture_id)
            lecture.delete()
            messages.success(request, 'تم حذف المحاضرة بنجاح')
            return redirect('dashboard_lectures')
    
    # Pagination
    paginator = Paginator(lectures, 15)
    page = request.GET.get('page', 1)
    lectures = paginator.get_page(page)
    
    context = {
        'lectures': lectures,
        'branches': branches,
        'search': search,
    }
    return render(request, 'core/dashboard/lectures.html', context)

@login_required
@user_passes_test(is_staff)
def dashboard_quizzes(request):
    """إدارة الاختبارات"""
    quizzes = Quiz.objects.select_related('lecture', 'lecture__branch').prefetch_related('questions').all().order_by('-id')
    lectures = Lecture.objects.select_related('branch').all()
    
    # البحث
    search = request.GET.get('search', '')
    if search:
        quizzes = quizzes.filter(title__icontains=search)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add':
            title = request.POST.get('title')
            lecture_id = request.POST.get('lecture_id')
            quiz_type = request.POST.get('quiz_type')
            time_limit = request.POST.get('time_limit', 10)
            pass_score = request.POST.get('pass_score', 50)
            
            if title and lecture_id:
                lecture = get_object_or_404(Lecture, id=lecture_id)
                Quiz.objects.create(
                    lecture=lecture,
                    title=title,
                    quiz_type=quiz_type,
                    time_limit_minutes=time_limit,
                    pass_score=pass_score
                )
                messages.success(request, f'تم إضافة الاختبار "{title}" بنجاح')
                return redirect('dashboard_quizzes')
        
        elif action == 'delete':
            quiz_id = request.POST.get('quiz_id')
            quiz = get_object_or_404(Quiz, id=quiz_id)
            quiz.delete()
            messages.success(request, 'تم حذف الاختبار بنجاح')
            return redirect('dashboard_quizzes')
    
    # Pagination
    paginator = Paginator(quizzes, 15)
    page = request.GET.get('page', 1)
    quizzes = paginator.get_page(page)
    
    context = {
        'quizzes': quizzes,
        'lectures': lectures,
        'search': search,
        'quiz_types': Quiz.TYPE_CHOICES,
    }
    return render(request, 'core/dashboard/quizzes.html', context)

@login_required
@user_passes_test(is_staff)
def dashboard_students(request):
    """إدارة الطلاب"""
    students = User.objects.filter(is_staff=False).order_by('-date_joined')
    
    # البحث
    search = request.GET.get('search', '')
    if search:
        students = students.filter(Q(full_name__icontains=search) | Q(phone_number__icontains=search))
    
    # Pagination
    paginator = Paginator(students, 20)
    page = request.GET.get('page', 1)
    students = paginator.get_page(page)
    
    context = {
        'students': students,
        'search': search,
    }
    return render(request, 'core/dashboard/students.html', context)

@login_required
@user_passes_test(is_staff)
def dashboard_enrollments(request):
    """إدارة الاشتراكات"""
    enrollments = Enrollment.objects.select_related('student', 'course').prefetch_related('excluded_branches').all().order_by('-id')
    students = User.objects.filter(is_staff=False)
    courses = Course.objects.prefetch_related('branches').all()
    
    # البحث
    search = request.GET.get('search', '')
    if search:
        enrollments = enrollments.filter(
            Q(student__full_name__icontains=search) | 
            Q(course__title__icontains=search)
        )
    
    # الفلترة بالحالة
    status = request.GET.get('status')
    if status == 'active':
        enrollments = enrollments.filter(is_active=True)
    elif status == 'inactive':
        enrollments = enrollments.filter(is_active=False)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add':
            student_id = request.POST.get('student_id')
            course_id = request.POST.get('course_id')
            is_active = request.POST.get('is_active') == 'on'
            
            if student_id and course_id:
                student = get_object_or_404(User, id=student_id)
                course = get_object_or_404(Course, id=course_id)
                
                # التحقق من عدم وجود اشتراك مسبق
                if Enrollment.objects.filter(student=student, course=course).exists():
                    messages.warning(request, 'هذا الطالب مشترك بالفعل في هذا الكورس')
                else:
                    Enrollment.objects.create(
                        student=student,
                        course=course,
                        is_active=is_active
                    )
                    messages.success(request, 'تم إضافة الاشتراك بنجاح')
                return redirect('dashboard_enrollments')
        
        elif action == 'toggle':
            enrollment_id = request.POST.get('enrollment_id')
            enrollment = get_object_or_404(Enrollment, id=enrollment_id)
            enrollment.is_active = not enrollment.is_active
            enrollment.save()
            status_text = 'مفعّل' if enrollment.is_active else 'معلّق'
            messages.success(request, f'تم تحديث حالة الاشتراك إلى {status_text}')
            return redirect('dashboard_enrollments')
        
        elif action == 'delete':
            enrollment_id = request.POST.get('enrollment_id')
            enrollment = get_object_or_404(Enrollment, id=enrollment_id)
            enrollment.delete()
            messages.success(request, 'تم حذف الاشتراك بنجاح')
            return redirect('dashboard_enrollments')
    
    # Pagination
    paginator = Paginator(enrollments, 20)
    page = request.GET.get('page', 1)
    enrollments = paginator.get_page(page)
    
    context = {
        'enrollments': enrollments,
        'students': students,
        'courses': courses,
        'search': search,
    }
    return render(request, 'core/dashboard/enrollments.html', context)


# ========================================
# Notification Views
# ========================================

@login_required
def notifications_list(request):
    """عرض قائمة الإشعارات للطالب"""
    from .models import Notification
    notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    unread_count = notifications.filter(is_read=False).count()
    
    return render(request, 'core/notifications.html', {
        'notifications': notifications,
        'unread_count': unread_count,
    })

@login_required
def mark_notification_read(request, notification_id):
    """تحديد إشعار كمقروء"""
    from .models import Notification
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.is_read = True
    notification.save()
    
    if notification.link:
        return redirect(notification.link)
    return redirect('notifications')

@login_required
def mark_all_notifications_read(request):
    """تحديد جميع الإشعارات كمقروءة"""
    from .models import Notification
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    messages.success(request, 'تم تحديد جميع الإشعارات كمقروءة')
    return redirect('notifications')