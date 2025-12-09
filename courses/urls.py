from django.urls import path
from . import views

urlpatterns = [
    path('my-courses/', views.my_courses, name='my_courses'),
    path('<int:course_id>/', views.course_content, name='course_content'),
    path('lecture/<int:lecture_id>/', views.lecture_detail, name='lecture_detail'),
    path('quiz/<int:quiz_id>/', views.take_quiz, name='take_quiz'),
    path('result/<int:attempt_id>/', views.quiz_result, name='quiz_result'),
    # روابط مراجعة الواجبات للمساعدين
    path('homework-review/', views.homework_review_list, name='homework_review_list'),
    path('homework-review/<int:homework_id>/', views.homework_review, name='homework_review'),
]