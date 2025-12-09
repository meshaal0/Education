from django import forms
from .models import Homework

class MultipleFileInput(forms.ClearableFileInput):
    """Widget for uploading multiple files"""
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    """Field for handling multiple file uploads"""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultipleFileInput(attrs={
            'accept': 'image/*',
            'class': 'form-control',
            'id': 'homework-images'
        }))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = [single_file_clean(data, initial)]
        return result

class HomeworkForm(forms.Form):
    """نموذج رفع الواجب مع دعم صور متعددة"""
    images = MultipleFileField(
        required=True,
        label="صور الواجب"
    )

class HomeworkReviewForm(forms.ModelForm):
    """نموذج مراجعة الواجب من قبل المساعد"""
    class Meta:
        model = Homework
        fields = ['status', 'feedback']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'feedback': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'اكتب ملاحظاتك وتعليقك على الواجب هنا...'
            })
        }
        labels = {
            'status': 'حالة الواجب',
            'feedback': 'التعليق'
        }