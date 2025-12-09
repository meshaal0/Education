# حل مشكلة عدم ظهور فيديوهات YouTube

## المشكلة
الفيديوهات لا تعمل في التطبيق رغم أنها تعمل في المتصفح الخفي (Incognito Mode)

## السبب
المشكلة تحدث بسبب:
1. إعدادات الخصوصية والكوكيز في المتصفح
2. سياسة CORS وإعدادات الأمان في YouTube
3. معاملات URL غير صحيحة للتضمين

## الحل المطبق

### 1. تعديل `courses/models.py`
تم تحديث دالة `embed_url` لاستخدام `youtube-nocookie.com` بدلاً من `youtube.com` العادي.

```python
@property
def embed_url(self):
    """إنشاء رابط تضمين YouTube مع المعاملات الصحيحة"""
    video_id = self.get_video_id()
    if video_id:
        # استخدام youtube-nocookie لتجاوز مشاكل الخصوصية والكوكيز
        domain = "https://www.youtube-nocookie.com"
        
        #  المعاملات المهمة:
        params = "autoplay=0&controls=1&rel=0&modestbranding=1&enablejsapi=1&fs=1&disablekb=0"
        
        return f"{domain}/embed/{video_id}?{params}"
        
    return ""
```

#### شرح المعاملات:
- `autoplay=0`: عدم التشغيل التلقائي للفيديو
- `controls=1`: إظهار أدوات التحكم (تشغيل، إيقاف، صوت، إلخ)
- `rel=0`: عدم إظهار فيديوهات مقترحة من قنوات أخرى في نهاية الفيديو
- `modestbranding=1`: تقليل ظهور شعار YouTube في المشغل
- `enablejsapi=1`: تفعيل JavaScript API للتحكم البرمجي بالمشغل
- `fs=1`: السماح بوضع الشاشة الكاملة
- `disablekb=0`: السماح باستخدام لوحة المفاتيح للتحكم

### 2. تعديل `lecture_detail.html`
يجب تحديث iframe الفيديو ليتضمن الصلاحيات اللازمة:

```html
<iframe 
    src="{{ lecture.embed_url }}" 
    title="{{ lecture.title }}" 
    frameborder="0"
    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
    allowfullscreen
    referrerpolicy="strict-origin-when-cross-origin"
    sandbox="allow-same-origin allow-scripts allow-presentation allow-forms"
    loading="lazy">
</iframe>
```

#### شرح الصلاحيات:
- `allow="..."`: تحديد الصلاحيات المسموح بها للفيديو
- `allowfullscreen`: السماح بالشاشة الكاملة
- `referrerpolicy="strict-origin-when-cross-origin"`: سياسة الإحالة للحفاظ على الخصوصية
- `sandbox="..."`: تحديد الأذونات الأمنية للـ iframe
- `loading="lazy"`: تحميل الفيديو عند الحاجة لتحسين الأداء

## لماذا يعمل في المتصفح الخفي؟

المتصفح الخفي (Incognito):
- لا يحتفظ بالكوكيز
- لا يطبق إعدادات الخصوصية الصارمة
- أقل تقييداً من حيث CORS

## الخطوات التالية

1. **تحديث الموديل**:
   - الملف محدّث بالفعل في `courses/models.py`
   
2. **إعادة تشغيل السيرفر**:
```bash
Scripts\python.exe manage.py runserver
```

3. **مسح الكاش**:
   - افتح المتصفح
   - اضغط Ctrl + Shift + Delete
   - امسح الكاش والكوكيز

4. **اختبار الفيديو**:
   - افتح صفحة المحاضرة
   - يجب أن يعمل الفيديو الآن بدون مشاكل

## حلول إضافية إذا لم تنجح

### الحل 1: استخدام رابط مباشر
إذا لم تنجح الحلول السابقة، يمكن إضافة معامل `origin`:

```python
origin = "http://127.0.0.1:8000"
params = f"autoplay=0&controls=1&rel=0&origin={origin}"
```

### الحل 2: إعدادات المتصفح
تأكد من أن المتصفح يسمح بتضمين iframe:
1. افتح إعدادات المتصفح
2. اذهب لإعدادات الخصوصية
3. تأكد من أن "Block third-party cookies" غير مفعّل
   
### الحل 3: HTTPS
إذا كنت تستخدم HTTPS، استخدم نفس البروتوكول:
- إذا كان موقعك HTTPS، استخدم `https://` في الـ origin
- إذا كان موقعك HTTP، استخدم `http://` في الـ origin

## معلومات مهمة

- **youtube-nocookie.com** هو نطاق رسمي من Google
- يوفر نفس المحتوى لكن بدون تعقب الكوكيز
- مناسب للتطبيقات التي تحترم خصوصية المستخدم
- يعمل بشكل موثوق في معظم المتصفحات

## الاختبار

بعد تطبيق الحلول:
1. افتح صفحة المحاضرة
2. يجب أن ترى الفيديو يعمل بشكل طبيعي
3. جرب التحكم بالفيديو (تشغيل، إيقاف، صوت)
4. جرب وضع الشاشة الكاملة

إذا ظهرت أي مشاكل، تحقق من:
- Console في المتصفح (F12) لرؤية الأخطاء
- أن رابط الفيديو صحيح في قاعدة البيانات
- أن الفيديو ليس خاصاً أو محظوراً على YouTube
