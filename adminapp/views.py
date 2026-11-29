import json
from django.http import JsonResponse
from django.shortcuts import render,redirect
from django.contrib import messages
from django.db import transaction, IntegrityError
from django.db.models import ProtectedError
from mainapp.models import *
from mainapp.utils import send_employee_added_email


# Create your views here.

def admindash(request):
    if 'adminid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('adminlogin')
    adminid = request.session.get('adminid')
    total_files = File.objects.all().count()  
    pending_files = File.objects.filter(status='OPEN').count()
    inprocess_files = File.objects.filter(status='IN_PROGRESS').count()
    completed_files = File.objects.filter(status='CLOSED').count()
    total_departments = Department.objects.all().count()
    total_employees = Employee.objects.all().count()
    recent_files = File.objects.select_related(
        'current_holder','current_holder__department'
    ).order_by('-created_at')[:10]


    status_chart_data = {
                'labels': ['Open', 'In Progress', 'Closed'],
                        'series': [pending_files, inprocess_files, completed_files],
    }

 
    context = {
        'adminid' : adminid,
        'total_files': total_files,
        'pending_files': pending_files,
        'inprocess_files': inprocess_files,
        'completed_files': completed_files,
        'total_departments': total_departments,
        'total_employees': total_employees,
        'recent_files': recent_files,
        'status_chart_json': json.dumps(status_chart_data),

    }

    return render(request, 'admindash.html' ,context)



def adminlogout(request):
    if 'adminid' in request.session:
        del request.session['adminid']
        messages.success(request, "Logged out successfully")
    return redirect('adminlogin')

def adminbase(request):
    return render(request, 'adminbase.html')

def adddept(request):
    if 'adminid' not in request.session:
        messages.error(request, "Please login first")
        return redirect('adminlogin')
    adminid = request.session.get('adminid')
    context = {'adminid': adminid}

    if request.method == "POST":
        dept_name = request.POST.get('dept_name', '').strip()
        if Department.objects.filter(dept_name__iexact=dept_name).exists():
            messages.error(request, 'A department with this name already exists.')
            return redirect('adddept')

        dep = Department(dept_name=dept_name)
        dep.save()
        messages.success(request, "Department added successfully")
        return redirect('viewdept')

    return render(request, 'adddept.html', context)

def viewdept(request):
    if 'adminid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('adminlogin')
    adminid = request.session.get('adminid')
    departments = Department.objects.all()   

    context = {
        
        'adminid' : adminid,
        'departments': departments,          

        

    }

    return render(request, 'viewdept.html' ,context)

def deletedept(request, id):
    if 'adminid' not in request.session:
        messages.warning(request, "You are not logged in ")
        return redirect('adminlogin')

    try:
        dept = Department.objects.get(id=id)
    except Department.DoesNotExist:
        messages.error(request, "That department no longer exists")
        return redirect('viewdept')

    try:
        dept.delete()
        messages.success(request, "Department deleted successfully")
    except ProtectedError:
        messages.error(
            request,
            "This department can't be deleted because one or more of its employees "
            "still have files assigned to them. Reassign/close those files first."
        )
    return redirect('viewdept')



def addemp(request):
    if 'adminid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('adminlogin')
    adminid = request.session.get('adminid')
    departments = Department.objects.all()   

    context = {
        'adminid' : adminid,
        'departments': departments,          

    }

    if request.method == "POST":
        empid  = request.POST.get('empid')
        name = request.POST.get('name')
        contactno = request.POST.get('contactno')
        email = (request.POST.get('email') or '').strip()
        designation = request.POST.get('designation')
        department_id= request.POST.get('department_id')
        department = Department.objects.get(id=department_id)

        # Use a DB-level lock + atomic block so that two near-simultaneous
        # submissions (e.g. double-click on "Add") can't both pass the
        # "email exists" check before either one has actually saved a row.
        try:
            with transaction.atomic():
                if LoginInfo.objects.select_for_update().filter(username__iexact=email).exists():
                    messages.warning(request, "The email is already registered ")
                    return redirect("addemp")

                default_password = "12345678"
                log = LoginInfo.objects.create(usertype='employee', username=email, password=default_password)
                emp = Employee.objects.create(log=log, empid=empid, name=name, contactno=contactno, email=email, designation=designation, department=department)
        except IntegrityError:
            # Safety net in case two requests raced past the check above
            messages.warning(request, "The email is already registered ")
            return redirect("addemp")

        # Notify the employee by email that their account was created
        send_employee_added_email(name, email, default_password)

        messages.success(request, "Employee added successfully. A notification email has been sent to the employee.")
        return redirect("viewemp")


    return render(request, 'addemp.html' ,context)

def viewemp(request):
    if 'adminid' not in request.session:
        messages.error(request, "Please login first")
        return redirect('adminlogin')

    adminid = request.session.get('adminid')
    emps = Employee.objects.all().order_by('empid')
    context = {
        'adminid': adminid,
        'emps': emps,
    }
    return render(request, 'viewemp.html', context)
    

def adminpass(request):
    if 'adminid' not in request.session:
        messages.error(request, "Please login first")
        return redirect('adminlogin')
    adminid = request. session.get('adminid')
    context = {
        'adminid' : adminid,
    }
    if request.method == "POST":
        oldpwd = request.POST.get('oldpwd')
        newpwd = request.POST.get('newpwd')
        cnfpwd = request.POST.get('cnfpwd')
        admin = LoginInfo.objects.get(username=adminid)
        if newpwd !=cnfpwd:
            messages.warning(request, "New password and conform password should be same")
            return redirect('adminpass')
        if oldpwd != admin.password:
            messages.error(request, "Old password is Incorrect ")
            return redirect('adminpass')
        if newpwd ==admin.password:
            messages.warning(request, "You cant set privious password please enter new password")
            return redirect('adminpass')
        admin.password=newpwd
        admin.save()
        messages.success(request, "Password change successfully")
        return redirect('adminpass')

    return render(request, "adminpass.html", context)

def deleteemp(request, id):
    if 'adminid' not in request.session:
        messages.warning(request, "You are not logged in ")
        return redirect('adminlogin')

    try:
        emp = Employee.objects.get(id=id)
    except Employee.DoesNotExist:
        messages.error(request, "That employee no longer exists")
        return redirect('viewemp')

    try:
        emp.delete()
        messages.success(request, "Employee deleted successfully")
    except ProtectedError:
        messages.error(
            request,
            "This employee can't be deleted because they still have files "
            "assigned to them (initiated or currently holding). Reassign/close those files first."
        )
    return redirect('viewemp')


def allfiles(request):
    if 'adminid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('adminlogin')
    adminid = request.session.get('adminid')
    files = File.objects.all()


    context = {
        
        'adminid' : adminid,
        'files':files,          

        

    }

    return render(request, 'allfiles.html' ,context)


def status_chart_data_api(request):
    if 'adminid' not in request.session:
        return JsonResponse({'error': 'Not authenticated'}, status=403)
    pending_files = File.objects.filter(status='OPEN').count()
    inprocess_files = File.objects.filter(status='IN_PROGRESS').count()
    completed_files = File.objects.filter(status='CLOSED').count()

    data = {
        'labels': ['Open', 'In Progress', 'Closed'],
        'series': [pending_files, inprocess_files, completed_files],
    }
    return JsonResponse(data)

    
    

    