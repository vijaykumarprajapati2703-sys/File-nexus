import random
from django.core.mail import send_mail
from django.conf import settings


def generate_otp():
    """Generate a random 6 digit OTP as a string."""
    return str(random.randint(100000, 999999))


def send_employee_added_email(name, email, password):
    """Email sent to an employee when the admin adds them to the portal."""
    subject = "Welcome to FileNexus - Account Created"
    message = (
        f"Dear {name},\n\n"
        f"You are added in portal successfully.\n\n"
        f"Your login details are:\n"
        f"Email / Username : {email}\n"
        f"Password         : {password}\n\n"
        f"Please login using the above credentials and change your password "
        f"after your first login.\n\n"
        f"Regards,\n"
        f"FileNexus"
    )
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
        return True
    except Exception:
        return False


def send_file_received_email(employee_name, employee_email, file_no, file_title):
    """Email sent to an employee whenever a file is forwarded/returned to them."""
    subject = "New File Received - FileNexus"
    message = (
        f"Dear {employee_name},\n\n"
        f"You have received a new file. Please go and check.\n\n"
        f"File No : {file_no}\n"
        f"Title   : {file_title}\n\n"
        f"Please login to the portal to view the file details.\n\n"
        f"Regards,\n"
        f"FileNexus"
    )
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [employee_email], fail_silently=True)
        return True
    except Exception:
        return False


def send_otp_email(email, otp):
    """Email sent with the OTP for the 'forgot password' flow."""
    subject = "Password Reset OTP - FileNexus"
    message = (
        f"Your OTP for resetting your password is: {otp}\n\n"
        f"This OTP is valid for {settings.OTP_EXPIRY_MINUTES} minutes.\n\n"
        f"If you did not request this, please ignore this email.\n\n"
        f"Regards,\n"
        f"FileNexus"
    )
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
        return True
    except Exception:
        return False
