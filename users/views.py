from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from .forms import UserRegisterForm, UserLoginForm

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = UserRegisterForm()
    
    return render(request, 'users/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        # نمرر request للفورم
        form = UserLoginForm(request=request, data=request.POST)
        if form.is_valid():
            # نحصل على المستخدم من cleaned_data (الذي تم التحقق منه في forms.py)
            user = form.cleaned_data.get('user')
            
            # فحص أمان أخير للتأكد أن المستخدم ليس None
            if user is not None:
                login(request, user)
                # إذا كان أدمن يذهب للوحة التحكم، وإلا للصفحة الرئيسية
                if user.is_staff:
                    return redirect('/admin/')
                return redirect('home')
    else:
        form = UserLoginForm()

    return render(request, 'users/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('login')