from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from webpush import send_user_notification
from .models import Course, Branch, Lecture, Quiz, QuizAttempt, Enrollment, Question, Choice, Homework, HomeworkImage, StudentAnswer
from .forms import HomeworkForm, HomeworkReviewForm
from core.models import Notification

def is_staff_member(user):
    """التحقق من أن المستخدم مساعد (staff)"""
    return user.is_staff

@login_required
def my_courses(request):
    enrollments = Enrollment.objects.filter(student=request.user).select_related('course').prefetch_related('excluded_branches')
    return render(request, 'courses/my_courses.html', {'enrollments': enrollments})

@login_required
def course_content(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course, is_active=True)
    
    # جلب الفروع المسموحة فقط
    allowed_branches = course.branches.exclude(id__in=enrollment.excluded_branches.all().values_list('id', flat=True))
    
    return render(request, 'courses/course_content.html', {
        'course': course,
        'branches': allowed_branches
    })


@login_required
def lecture_detail(request, lecture_id):
    # 1. جلب المحاضرة
    lecture = get_object_or_404(Lecture, id=lecture_id)
    
    # 2. التحقق من الاشتراك
    enrollment = Enrollment.objects.filter(
        student=request.user, 
        course=lecture.branch.course, 
        is_active=True
    ).first()

    if not enrollment:
        return render(request, 'courses/error.html', {'message': 'لست مشتركاً في هذا الكورس أو الحساب غير مفعل'})

    # 3. التحقق من الاستثناء
    if lecture.branch in enrollment.excluded_branches.all():
         return render(request, 'courses/error.html', {'message': 'عذراً، هذا القسم غير متاح لك.'})

    # 4. منطق القفل الرئيسي (لمنع الدخول عبر الرابط المباشر)
    prev_lecture = Lecture.objects.filter(branch=lecture.branch, order__lt=lecture.order).order_by('-order').first()
    
    if prev_lecture:
        mandatory_quiz = Quiz.objects.filter(lecture=prev_lecture, quiz_type='mandatory').first()
        if mandatory_quiz:
            passed_prev = QuizAttempt.objects.filter(student=request.user, quiz=mandatory_quiz, passed=True).exists()
            if not passed_prev:
                return render(request, 'courses/locked.html', {'prev_lecture': prev_lecture})

    # ============================================================
    # 5. منطق القائمة الجانبية (حساب lectures_with_status)
    # ============================================================
    all_lectures = lecture.branch.lectures.all().order_by('order')
    lectures_with_status = []
    
    # متغير لتتبع هل المسار مفتوح أم لا (أول محاضرة دائماً مفتوحة)
    is_unlocked = True 
    
    for lec in all_lectures:
        # تحديد حالة المحاضرة الحالية في الحلقة
        status = 'locked'
        
        # هل اجتاز الطالب الاختبار الإلزامي لهذه المحاضرة؟ (لنحدد هل يفتح ما بعدها)
        lec_mandatory_quiz = Quiz.objects.filter(lecture=lec, quiz_type='mandatory').first()
        is_passed = False
        
        if lec_mandatory_quiz:
            is_passed = QuizAttempt.objects.filter(student=request.user, quiz=lec_mandatory_quiz, passed=True).exists()
        else:
            # إذا لم يوجد اختبار إلزامي، نعتبرها "مجتازة" لكي لا تغلق ما بعدها
            is_passed = True

        # تحديد الأيقونة واللون في القائمة
        if not is_unlocked:
            status = 'locked'
        elif lec.id == lecture.id:
            status = 'current'
        elif is_passed:
            status = 'completed'
        else:
            status = 'open' # مفتوحة لكن لم ينجح في اختبارها بعد

        lectures_with_status.append({
            'obj': lec,
            'status': status
        })

        # تحديث حالة القفل للمحاضرة القادمة في الحلقة
        # إذا لم ينجح في الحالية، القادمة ستكون مغلقة
        if not is_passed:
            is_unlocked = False

    # ============================================================

    # 6. التعامل مع التنقل (التالي والسابق للأزرار العلوية)
    next_lecture = Lecture.objects.filter(branch=lecture.branch, order__gt=lecture.order).order_by('order').first()

    # 7. معالجة الواجب - دعم صور متعددة
    form = HomeworkForm()
    existing_homework = Homework.objects.filter(student=request.user, lecture=lecture).first()
    
    if request.method == 'POST':
        form = HomeworkForm(request.POST, request.FILES)
        images = request.FILES.getlist('images')
        
        if images:
            # إنشاء واجب جديد
            homework = Homework.objects.create(
                student=request.user,
                lecture=lecture,
                status='pending'
            )
            
            # حفظ جميع الصور
            for image in images:
                HomeworkImage.objects.create(homework=homework, image=image)
            
            messages.success(request, f'تم رفع الواجب بنجاح ({len(images)} صور)')
            return redirect('lecture_detail', lecture_id=lecture.id)
        else:
            messages.error(request, 'يرجى اختيار صور للرفع')

    # 8. جلب الكويزات وعرض الدرجات
    quizzes = lecture.quizzes.all()
    # معرفة هل الطالب أكمل المحاضرة الحالية (نجح في الإلزامي) لعرض الشارة
    is_current_completed = False 
    
    # 9. جلب الفروع للقائمة المنسدلة
    all_branches = lecture.branch.course.branches.all()

    for quiz in quizzes:
        attempt = QuizAttempt.objects.filter(student=request.user, quiz=quiz).last()
        quiz.last_attempt = attempt # إرسال المحاولة للقالب
        
        if quiz.quiz_type == 'mandatory' and attempt and attempt.passed:
            is_current_completed = True

    # إذا لم يكن هناك كويز إلزامي أصلاً، نعتبرها مكتملة
    if not quizzes.filter(quiz_type='mandatory').exists():
        is_current_completed = True

    return render(request, 'courses/lecture_detail.html', {
        'lecture': lecture,
        'lectures_list': lectures_with_status,
        'quizzes': quizzes,
        'form': form,
        'next_lecture': next_lecture,
        'prev_lecture': prev_lecture,
        'is_completed': is_current_completed,
        'all_branches': all_branches,
        'existing_homework': existing_homework,
    })

@login_required
def take_quiz(request, quiz_id):
    # استخدام get_object_or_404 لضمان عدم توقف الموقع إذا كان الرقم خطأ
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # فحص الاشتراك مرة أخرى للأمان
    enrollment = Enrollment.objects.filter(
        student=request.user, 
        course=quiz.lecture.branch.course, 
        is_active=True
    ).first()
    
    if not enrollment or (quiz.lecture.branch in enrollment.excluded_branches.all()):
        return redirect('my_courses')

    # التحقق من عدد المحاولات
    if quiz.max_attempts > 0:  # إذا كان هناك حد للمحاولات
        attempts_count = QuizAttempt.objects.filter(
            student=request.user,
            quiz=quiz
        ).count()
        
        if attempts_count >= quiz.max_attempts:
            messages.error(request, f'لقد استنفذت جميع المحاولات المسموحة ({quiz.max_attempts} محاولات)')
            return redirect('lecture_detail', lecture_id=quiz.lecture.id)
        
        # حساب المحاولات المتبقية
        remaining_attempts = quiz.max_attempts - attempts_count
    else:
        # بدون حد
        attempts_count = QuizAttempt.objects.filter(student=request.user, quiz=quiz).count()
        remaining_attempts = None

    if request.method == 'POST':
        score = 0
        total_questions = quiz.questions.count()
        
        # إنشاء محاولة جديدة أولاً
        attempt = QuizAttempt.objects.create(
            student=request.user,
            quiz=quiz,
            score=0,  # سيتم تحديثها لاحقاً
            passed=False
        )
        
        # حساب النتيجة وحفظ الإجابات
        if total_questions > 0:
            for question in quiz.questions.all():
                selected_choice_id = request.POST.get(f'question_{question.id}')
                selected_choice = None
                is_correct = False
                
                if selected_choice_id:
                    selected_choice = question.choices.filter(id=selected_choice_id).first()
                    if selected_choice and selected_choice.is_correct:
                        is_correct = True
                        score += 1
                
                # حفظ إجابة الطالب
                StudentAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    selected_choice=selected_choice,
                    is_correct=is_correct
                )
            
            final_score = (score / total_questions) * 100
        else:
            final_score = 0
            
        passed = final_score >= quiz.pass_score
        
        # تحديث المحاولة بالنتيجة النهائية
        attempt.score = final_score
        attempt.passed = passed
        attempt.save()
        
        # التوجيه لصفحة النتيجة
        return redirect('quiz_result', attempt_id=attempt.id)

    # ترتيب الأسئلة عشوائياً عند GET
    questions = quiz.questions.all().order_by('?')
    
    return render(request, 'courses/take_quiz.html', {
        'quiz': quiz,
        'questions': questions,
        'current_attempt': attempts_count + 1,
        'remaining_attempts': remaining_attempts,
    })

@login_required
def quiz_result(request, attempt_id):
    """عرض نتيجة الاختبار مع تفاصيل الإجابات"""
    attempt = get_object_or_404(QuizAttempt, id=attempt_id, student=request.user)
    quiz = attempt.quiz
    
    # جلب إجابات الطالب مع الأسئلة
    answers = attempt.answers.select_related('question', 'selected_choice').all()
    
    # تجهيز البيانات للعرض
    questions_data = []
    for answer in answers:
        question = answer.question
        correct_choice = question.choices.filter(is_correct=True).first()
        
        questions_data.append({
            'question': question,
            'selected_choice': answer.selected_choice,
            'correct_choice': correct_choice,
            'is_correct': answer.is_correct,
            'all_choices': question.choices.all()
        })
    
    # حساب الإحصائيات
    correct_count = sum(1 for q in questions_data if q['is_correct'])
    wrong_count = len(questions_data) - correct_count
    
    context = {
        'attempt': attempt,
        'quiz': quiz,
        'questions_data': questions_data,
        'correct_count': correct_count,
        'wrong_count': wrong_count,
    }
    
    return render(request, 'courses/quiz_result.html', context)


# ============================================================
# صفحات المساعدين لمراجعة الواجبات
# ============================================================

@login_required
@user_passes_test(is_staff_member)
def homework_review_list(request):
    """قائمة الواجبات للمراجعة - للمساعدين فقط"""
    status_filter = request.GET.get('status', 'pending')
    course_filter = request.GET.get('course', '')
    
    homeworks = Homework.objects.select_related(
        'student', 'lecture', 'lecture__branch', 'lecture__branch__course'
    ).prefetch_related('images')
    
    if status_filter:
        homeworks = homeworks.filter(status=status_filter)
    
    if course_filter:
        homeworks = homeworks.filter(lecture__branch__course_id=course_filter)
    
    courses = Course.objects.all()
    
    return render(request, 'courses/homework_review_list.html', {
        'homeworks': homeworks,
        'courses': courses,
        'current_status': status_filter,
        'current_course': course_filter,
    })

@login_required
@user_passes_test(is_staff_member)
def homework_review(request, homework_id):
    """مراجعة واجب محدد - للمساعدين فقط"""
    homework = get_object_or_404(
        Homework.objects.select_related('student', 'lecture').prefetch_related('images'),
        id=homework_id
    )
    
    if request.method == 'POST':
        form = HomeworkReviewForm(request.POST, instance=homework)
        if form.is_valid():
            homework = form.save(commit=False)
            homework.reviewed_by = request.user
            homework.reviewed_at = timezone.now()
            homework.save()
            
            # إنشاء إشعار للطالب
            status_text = dict(Homework.STATUSES).get(homework.status, homework.status)
            notification = Notification.objects.create(
                recipient=homework.student,
                notification_type='homework_reviewed',
                title=f'تم مراجعة واجبك',
                message=f'تم مراجعة واجبك في "{homework.lecture.title}" - الحالة: {status_text}',
                link=f'/courses/lecture/{homework.lecture.id}/'
            )
            
            # إرسال Push Notification
            try:
                payload = {
                    'head': 'تم مراجعة الواجب',
                    'body': f'الحالة: {status_text}',
                    'url': f'/courses/lecture/{homework.lecture.id}/'
                }
                send_user_notification(user=homework.student, payload=payload, ttl=1000)
            except Exception as e:
                # لا نوقف العملية إذا فشل الإشعار
                pass
            
            messages.success(request, 'تم حفظ المراجعة بنجاح وتم إرسال إشعار للطالب')
            return redirect('homework_review_list')
    else:
        form = HomeworkReviewForm(instance=homework)
    
    return render(request, 'courses/homework_review.html', {
        'homework': homework,
        'form': form,
    })