from django.db import models
from django.conf import settings
from django.utils import timezone
import re

# 1. الكورس
class Course(models.Model):
    TYPES = (('sharia', 'شرعي'), ('fiqh', 'فقه'))
    title = models.CharField(max_length=200, verbose_name="اسم الكورس")
    course_type = models.CharField(choices=TYPES, max_length=20, verbose_name="النوع")
    
    def __str__(self): 
        return self.title

# 2. الفرع
class Branch(models.Model):
    course = models.ForeignKey(Course, related_name='branches', on_delete=models.CASCADE)
    name = models.CharField(max_length=100, verbose_name="اسم الفرع")
    
    def __str__(self): 
        return f"{self.course.title} - {self.name}"

# 3. المحاضرة
class Lecture(models.Model):
    branch = models.ForeignKey(Branch, related_name='lectures', on_delete=models.CASCADE)
    title = models.CharField(max_length=200, verbose_name="العنوان")
    order = models.PositiveIntegerField(default=1, verbose_name="الترتيب")
    video_url = models.URLField(verbose_name="رابط الفيديو (YouTube)", help_text="ضع رابط الفيديو العادي من يوتيوب")

    class Meta:
        ordering = ['order']
        verbose_name = "محاضرة"
        verbose_name_plural = "المحاضرات"

    def __str__(self):
        return self.title

    def get_video_id(self):
        url = self.video_url
        if not url: 
            return None
            
        patterns = [
            r'(?:v=|\\/)([0-9A-Za-z_-]{11}).*',
            r'(?:youtu\\.be\\/)([0-9A-Za-z_-]{11})',
            r'(?:embed\\/)([0-9A-Za-z_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    @property
    def embed_url(self):
        video_id = self.get_video_id()
        if video_id:
            domain = "https://www.youtube-nocookie.com"
            
            params = [
                "autoplay=0",              
                "controls=1",              
                "rel=0",                   
                "modestbranding=1",        
                "color=white",             
                "showinfo=0",              # إخفاء عنوان الفيديو ومعلوماته
                "iv_load_policy=3",        # إخفاء التعليقات التوضيحية
                "cc_load_policy=0",        # عدم إظهار الترجمة افتراضياً
                "disablekb=1",             # تعطيل اختصارات لوحة المفاتيح
                "fs=1",                    # السماح بالشاشة الكاملة
                "playsinline=1",           # تشغيل داخل الصفحة (للموبايل)
                "enablejsapi=1",           # تفعيل JavaScript API
                "origin=http://127.0.0.1:8000",  # تحديد المصدر
                "widget_referrer=http://127.0.0.1:8000"  # المرجع
            ]
            
            params_string = "&".join(params)
            return f"{domain}/embed/{video_id}?{params_string}"
            
        return ""

# 4. نظام الاختبارات (Quiz System)
class Quiz(models.Model):
    TYPE_CHOICES = (
        ('mandatory', 'إلزامي (لفتح المحاضرة التالية)'),
        ('optional', 'اختياري (لقياس الفهم)'),
    )
    lecture = models.ForeignKey(Lecture, related_name='quizzes', on_delete=models.CASCADE)
    quiz_type = models.CharField(choices=TYPE_CHOICES, max_length=10, verbose_name="نوع الاختبار")
    title = models.CharField(max_length=200, verbose_name="عنوان الاختبار")
    description = models.TextField(blank=True, verbose_name="وصف/تعليمات")
    time_limit_minutes = models.PositiveIntegerField(default=10, verbose_name="وقت الاختبار (دقائق)")
    pass_score = models.PositiveIntegerField(default=50, verbose_name="درجة النجاح %")
    max_attempts = models.PositiveIntegerField(
        default=3,
        verbose_name="عدد المحاولات المسموحة",
        help_text="عدد مرات السماح للطالب بإعادة الاختبار (0 = بدون حد)"
    )

    def __str__(self): 
        return f"{self.get_quiz_type_display()} - {self.lecture.title}"

class Question(models.Model):
    quiz = models.ForeignKey(Quiz, related_name='questions', on_delete=models.CASCADE)
    text = models.TextField(verbose_name="نص السؤال")
        
    def __str__(self): 
        return self.text[:50]

class Choice(models.Model):
    question = models.ForeignKey(Question, related_name='choices', on_delete=models.CASCADE)
    text = models.CharField(max_length=200, verbose_name="الخيار")
    is_correct = models.BooleanField(default=False, verbose_name="هل هي الإجابة الصحيحة؟")

    def __str__(self): 
        return self.text

# 5. نتائج الطلاب
class QuizAttempt(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    score = models.FloatField(verbose_name="الدرجة المئوية")
    passed = models.BooleanField(default=False)
    date_taken = models.DateTimeField(auto_now_add=True)

    def __str__(self): 
        return f"{self.student} - {self.quiz}"

# 5.1 إجابات الطالب على الأسئلة
class StudentAnswer(models.Model):
    """حفظ إجابة الطالب على كل سؤال لعرضها في مراجعة النتيجة"""
    attempt = models.ForeignKey(QuizAttempt, related_name='answers', on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_choice = models.ForeignKey(Choice, null=True, blank=True, on_delete=models.SET_NULL)
    is_correct = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = "إجابة الطالب"
        verbose_name_plural = "إجابات الطلاب"
    
    def __str__(self):
        return f"{self.attempt.student} - {self.question.text[:30]}"

# 6. الاشتراك
class Enrollment(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=False)
    excluded_branches = models.ManyToManyField(Branch, blank=True)

# 7. الواجبات المنزلية
class Homework(models.Model):
    """الواجب المنزلي مع دعم المراجعة"""
    STATUSES = (
        ('pending', 'قيد المراجعة'),
        ('approved', 'مقبول'),
        ('needs_revision', 'يحتاج تعديل'),
    )
    
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        related_name='homeworks',
        verbose_name="الطالب"
    )
    lecture = models.ForeignKey(
        Lecture, 
        on_delete=models.CASCADE,
        related_name='homeworks',
        verbose_name="المحاضرة"
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUSES, 
        default='pending',
        verbose_name="الحالة"
    )
    feedback = models.TextField(blank=True, verbose_name="تعليق المساعد")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_homeworks',
        verbose_name="المراجع"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name="تاريخ المراجعة")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الرفع")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاريخ التحديث")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "واجب"
        verbose_name_plural = "الواجبات"

    def __str__(self):
        return f"واجب {self.student} - {self.lecture.title}"

class HomeworkImage(models.Model):
    """صور الواجب - دعم صور متعددة"""
    homework = models.ForeignKey(
        Homework, 
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name="الواجب"
    )
    image = models.ImageField(upload_to='homeworks/', verbose_name="الصورة")
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الرفع")

    class Meta:
        verbose_name = "صورة واجب"
        verbose_name_plural = "صور الواجبات"

    def __str__(self):
        return f"صورة {self.homework}"