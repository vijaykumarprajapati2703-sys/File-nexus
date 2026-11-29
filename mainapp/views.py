from django.shortcuts import render, redirect
from .models import LoginInfo, Employee, PasswordResetOTP
from django.contrib import messages
from django.conf import settings
from .utils import generate_otp, send_otp_email

# Create your views here.
def index(request):
    return render(request, "index.html")
def contact(request):
    return render(request, 'contact.html')

def userlogin(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        try:
            user = LoginInfo.objects.get(username=username,password=password,usertype="employee")
            if user  is not None:
                messages.success(request,"Welcome user")
                request.session['eid'] = user.username

                return redirect('empdash')
        except LoginInfo.DoesNotExist:
            messages.warning(request, "Invalid username or password")
            return redirect('userlogin')
    return render(request, 'userlogin.html')

def adminlogin(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        try:
            admin = LoginInfo.objects.get(username=username, password=password,usertype="admin")
            if admin is not None:
                messages.success(request,"Welcome admin")
                request.session['adminid'] = admin.username
                return redirect('admindash')
        except LoginInfo.DoesNotExist:
             messages.warning(request,"Invalid user name or password")
        return redirect('adminlogin')
    
    return render(request, 'adminlogin.html')




def forgotpassword(request):
    """
    Employee 'forgot password' flow using an email OTP.
    Stage 1 : employee enters their registered email -> OTP is emailed to them.
    Stage 2 : employee enters the OTP + new password -> password is updated.
    """
    stage = 1

    if request.method == "POST":
        form_stage = request.POST.get('stage')

        if form_stage == "send_otp":
            email = request.POST.get('email', '').strip()
            if not Employee.objects.filter(email=email).exists():
                messages.error(request, "No employee account found with this email.")
                return render(request, 'forgotpassword.html', {'stage': 1})

            otp = generate_otp()
            PasswordResetOTP.objects.create(email=email, otp=otp)
            send_otp_email(email, otp)

            request.session['reset_email'] = email
            messages.success(request, "An OTP has been sent to your registered email.")
            return render(request, 'forgotpassword.html', {'stage': 2, 'email': email})

        elif form_stage == "resend_otp":
            email = request.session.get('reset_email')
            if not email:
                messages.error(request, "Session expired. Please enter your email again.")
                return render(request, 'forgotpassword.html', {'stage': 1})

            otp = generate_otp()
            PasswordResetOTP.objects.create(email=email, otp=otp)
            send_otp_email(email, otp)
            messages.success(request, "A new OTP has been sent to your email.")
            return render(request, 'forgotpassword.html', {'stage': 2, 'email': email})

        elif form_stage == "verify_reset":
            email = request.session.get('reset_email')
            otp_input = request.POST.get('otp', '').strip()
            newpwd = request.POST.get('newpwd')
            cnfpwd = request.POST.get('cnfpwd')

            if not email:
                messages.error(request, "Session expired. Please enter your email again.")
                return render(request, 'forgotpassword.html', {'stage': 1})

            if newpwd != cnfpwd:
                messages.error(request, "New password and confirm password should be same.")
                return render(request, 'forgotpassword.html', {'stage': 2, 'email': email})

            otp_obj = PasswordResetOTP.objects.filter(
                email=email, otp=otp_input, is_used=False
            ).order_by('-created_at').first()

            if not otp_obj:
                messages.error(request, "Invalid OTP. Please try again.")
                return render(request, 'forgotpassword.html', {'stage': 2, 'email': email})

            if otp_obj.is_expired():
                messages.error(request, "This OTP has expired. Please request a new one.")
                return render(request, 'forgotpassword.html', {'stage': 2, 'email': email})

            otp_obj.is_used = True
            otp_obj.save()

            log = LoginInfo.objects.get(username=email, usertype="employee")
            log.password = newpwd
            log.save()

            del request.session['reset_email']
            messages.success(request, "Password reset successfully. Please login with your new password.")
            return redirect('userlogin')

    return render(request, 'forgotpassword.html', {'stage': stage})