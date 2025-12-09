from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('notifications/', views.notifications_list, name='notifications'),
    path('notifications/mark-read/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='mark_all_read'),
    # Dashboard URLs
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/courses/', views.dashboard_courses, name='dashboard_courses'),
    path('dashboard/lectures/', views.dashboard_lectures, name='dashboard_lectures'),
    path('dashboard/quizzes/', views.dashboard_quizzes, name='dashboard_quizzes'),
    path('dashboard/students/', views.dashboard_students, name='dashboard_students'),
    path('dashboard/enrollments/', views.dashboard_enrollments, name='dashboard_enrollments'),
]