from django.contrib import admin
from django.utils.html import format_html
import nested_admin
from .models import Course, Branch, Lecture, Enrollment, Homework, HomeworkImage, Quiz, Question, Choice, QuizAttempt

# --- إعدادات الكويز المتداخلة ---
class ChoiceInline(nested_admin.NestedTabularInline):
    model = Choice
    extra = 2
    min_num = 2

class QuestionInline(nested_admin.NestedStackedInline):
    model = Question
    inlines = [ChoiceInline]
    extra = 1

@admin.register(Quiz)
class QuizAdmin(nested_admin.NestedModelAdmin):
    inlines = [QuestionInline]
    list_display = ('title', 'lecture', 'quiz_type', 'pass_score', 'time_limit_minutes')
    list_filter = ('quiz_type', 'lecture__branch__course')
    search_fields = ('title', 'lecture__title')
    autocomplete_fields = ['lecture']

# --- باقي الأدمن ---
class LectureInline(admin.StackedInline):
    model = Lecture
    extra = 0

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'course_type')

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    inlines = [LectureInline]
    list_display = ('name', 'course')

@admin.register(Lecture)
class LectureAdmin(admin.ModelAdmin):
    search_fields = ('title', 'branch__name')
    list_filter = ('branch__course',)

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'is_active')
    list_filter = ('is_active', 'course')
    filter_horizontal = ('excluded_branches',)

@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('student', 'quiz', 'score', 'passed', 'date_taken')
    list_filter = ('passed', 'quiz')
    readonly_fields = ('student', 'quiz', 'score', 'passed', 'date_taken')

# --- الواجبات ---
class HomeworkImageInline(admin.TabularInline):
    model = HomeworkImage
    extra = 0
    readonly_fields = ('image_preview',)
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height: 100px; max-width: 150px;" />', obj.image.url)
        return "-"
    image_preview.short_description = "معاينة"

@admin.register(Homework)
class HomeworkAdmin(admin.ModelAdmin):
    list_display = ('student', 'lecture', 'status', 'created_at', 'reviewed_by', 'reviewed_at')
    list_filter = ('status', 'lecture__branch__course', 'created_at')
    search_fields = ('student__full_name', 'lecture__title')
    readonly_fields = ('student', 'lecture', 'created_at', 'updated_at')
    inlines = [HomeworkImageInline]
    
    fieldsets = (
        ('معلومات الواجب', {
            'fields': ('student', 'lecture', 'created_at', 'updated_at')
        }),
        ('المراجعة', {
            'fields': ('status', 'feedback', 'reviewed_by', 'reviewed_at')
        }),
    )