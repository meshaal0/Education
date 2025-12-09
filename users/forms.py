from django import forms
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from .models import User

# --- فورم التسجيل (كما هو) ---
class UserRegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control mb-3'}), label="كلمة المرور")
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control mb-3'}), label="تأكيد كلمة المرور")

    class Meta:
        model = User
        fields = ['full_name', 'phone_number', 'password', 'confirm_password']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['full_name'].widget.attrs.update({'class': 'form-control mb-3'})
        self.fields['phone_number'].widget.attrs.update({'class': 'form-control mb-3'})

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if User.objects.filter(phone_number=phone).exists():
            raise ValidationError("رقم الهاتف هذا مسجل مسبقاً.")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password != confirm_password:
            raise ValidationError("كلمتا المرور غير متطابقتين.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user

# --- فورم تسجيل الدخول (التعديل هنا) ---
class UserLoginForm(forms.Form):
    phone_number = forms.CharField(
        label="رقم الهاتف", 
        widget=forms.TextInput(attrs={'class': 'form-control mb-3'})
    )
    password = forms.CharField(
        label="كلمة المرور", 
        widget=forms.PasswordInput(attrs={'class': 'form-control mb-3'})
    )

    def __init__(self, request=None, *args, **kwargs):
        # نستقبل الـ request لنمرره لدالة authenticate
        self.request = request
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        phone = cleaned_data.get('phone_number')
        password = cleaned_data.get('password')

        if phone and password:
            # استخدام authenticate بشكل صحيح
            # ملاحظة: username هنا تأخذ رقم الهاتف لأننا خصصنا الموديل
            user = authenticate(self.request, username=phone, password=password)
            
            if user is None:
                raise ValidationError("رقم الهاتف أو كلمة المرور غير صحيحة.")
            
            if not user.is_active:
                raise ValidationError("هذا الحساب غير مفعل.")

            # حفظ المستخدم الصحيح لنستخدمه في الـ View
            cleaned_data['user'] = user
            
        return cleaned_data