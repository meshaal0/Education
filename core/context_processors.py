from core.models import Notification

def notifications_context(request):
    """إضافة عدد الإشعارات غير المقروءة لكل الصفحات"""
    if request.user.is_authenticated:
        unread_count = Notification.objects.filter(
            recipient=request.user, 
            is_read=False
        ).count()
        return {'unread_notifications_count': unread_count}
    return {'unread_notifications_count': 0}
