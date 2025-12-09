from django.db import models
from django.conf import settings

class Notification(models.Model):
    """نموذج الإشعارات للطلاب"""
    TYPES = (
        ('homework_reviewed', 'تم مراجعة الواجب'),
        ('homework_comment', 'تعليق على الواجب'),
        ('new_lecture', 'محاضرة جديدة'),
        ('general', 'إشعار عام'),
    )
    
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name="المستلم"
    )
    notification_type = models.CharField(
        max_length=20, 
        choices=TYPES, 
        default='general',
        verbose_name="نوع الإشعار"
    )
    title = models.CharField(max_length=200, verbose_name="العنوان")
    message = models.TextField(verbose_name="الرسالة")
    link = models.CharField(max_length=500, blank=True, verbose_name="الرابط")
    is_read = models.BooleanField(default=False, verbose_name="مقروء")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "إشعار"
        verbose_name_plural = "الإشعارات"

    def __str__(self):
        return f"{self.title} - {self.recipient}"
