from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Lecture, Enrollment
from core.models import Notification
from webpush import send_user_notification

@receiver(post_save, sender=Lecture)
def notify_students_new_lecture(sender, instance, created, **kwargs):
    """إرسال إشعار للطلاب عند إضافة محاضرة جديدة"""
    if created:
        course = instance.branch.course
        # جلب جميع الطلاب المشتركين في هذا الكورس
        enrollments = Enrollment.objects.filter(
            course=course, 
            is_active=True
        ).exclude(
            excluded_branches=instance.branch
        ).select_related('student')
        
        for enrollment in enrollments:
            # إنشاء إشعار داخلي
            Notification.objects.create(
                recipient=enrollment.student,
                notification_type='new_lecture',
                title='محاضرة جديدة متاحة',
                message=f'تم إضافة محاضرة جديدة "{instance.title}" في {instance.branch.name}',
                link=f'/courses/lecture/{instance.id}/'
            )
            
            # إرسال Push Notification
            try:
                payload = {
                    'head': 'محاضرة جديدة 🎓',
                    'body': f'{instance.title} - {instance.branch.name}',
                    'url': f'/courses/lecture/{instance.id}/'
                }
                send_user_notification(user=enrollment.student, payload=payload, ttl=1000)
            except Exception:
                pass
