from django.shortcuts import render,redirect
from django.contrib import messages
from mainapp.models import *
from mainapp.utils import send_file_received_email
from django.db.models import Q


# Create your views here.

def empdash(request):
    if 'eid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('userlogin')
    eid = request.session.get('eid')
    emp = Employee.objects.get(email=eid)

    file_init = File.objects.filter(initiated_by=emp).count()
    pending_files = File.objects.filter(current_holder=emp, status="OPEN").count()
    in_process_files = File.objects.filter(current_holder=emp, status="IN_PROGRESS").count()
    closed_files = File.objects.filter(current_holder=emp, status="CLOSED").count()


    forwarded_files = File.objects.filter(initiated_by=emp).exclude(current_holder=emp).count()

    today = timezone.now().date()
    todays_files = File.objects.filter(initiated_by=emp, created_at__date=today).count()

    
    tracked_qs = File.objects.filter(initiated_by=emp).exclude(current_holder=emp).order_by('-created_at')[:10]
    tracked_files = []
    for f in tracked_qs:
        last_movement = f.movements.order_by('-moved_at').first()
        tracked_files.append({
            'file_no': f.file_no,
            'title': f.title,
            'location': f.current_holder.department.dept_name,
            'since': last_movement.moved_at if last_movement else f.created_at,
        })

    
    recent_files = File.objects.filter(initiated_by=emp).order_by('-created_at')[:10]

    context = {
        'eid': eid,
        'emp': emp,
        'file_init': file_init,
        'pending_files': pending_files,
        'in_process_files': in_process_files,
        'closed_files': closed_files,
        'forwarded_files': forwarded_files,
        'todays_files': todays_files,
        'tracked_files': tracked_files,
        'recent_files': recent_files,
    }
    return render(request, 'empdash.html', context)


def emplogout(request):
    if 'eid' in request.session:
        del request.session['eid']
        messages.success(request, "Logged out successfully")
    return redirect('userlogin')


def viewprofile(request):
    if 'eid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('userlogin')
    eid = request.session.get('eid')
    emp = Employee.objects.get(email=eid)
    context = {
        'eid' : eid,
        'emp':emp,
    }
    
    return render(request, 'viewprofile.html' ,context)

def updateprofile(request):
    if 'eid' not in request.session:
        messages.error(request, "Please login first")
        return redirect('userlogin')

    eid = request.session.get('eid')
    emp = Employee.objects.get(email=eid)

    if request.method == 'POST':
        emp.name = request.POST.get('name')
        emp.contactno = request.POST.get('contactno')
        emp.address = request.POST.get('address')

        if 'picture' in request.FILES:
            emp.picture = request.FILES['picture']

        emp.save()
        messages.success(request, "Profile updated successfully")
        return redirect('viewprofile')

    context = {
        'eid': eid,
        'emp': emp,
    }
    return render(request, 'updateprofile.html', context)



def initiatefile(request):
    if 'eid' not in request.session:
        messages.error(request, "Please login first")
        return redirect('userlogin')
    eid = request.session.get('eid')
    emp = Employee.objects.get(email=eid)
    employees = Employee.objects.all()
    context = {
        'eid': eid,
        'employees': employees
    }
    if request.method == "POST":
        title = request.POST.get('title')
        subject = request.POST.get('subject')
        file_attachment = request.FILES.get('file_attachment')
        emp_id = request.POST.get('emp_select')
        forwarded_to=Employee.objects.get(email=emp_id)
        fi = File.objects.create(
            title=title,
            subject=subject,
            file_attachment=file_attachment,
            initiated_by=emp,
            current_holder=forwarded_to
        )
        FileMovement.objects.create(

            file = fi,
            from_employee = emp,
            to_employee = forwarded_to,
            action = "CREATE",
            remarks = "File created successfully"


        )

        # Notify the employee the file was forwarded to
        send_file_received_email(forwarded_to.name, forwarded_to.email, fi.file_no, fi.title)

        messages.success(request, "File initiated successfully")
        return redirect('viewfiles')

    return render(request, 'initiatefile.html', context)




def viewfiles(request):
    if 'eid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('userlogin')
    eid = request.session.get('eid')
    emp = Employee.objects.get(email=eid)
    files = File.objects.filter(initiated_by= emp)
    context = {
        'eid' : eid,
        'files':files,
    }

    return render(request, 'viewfiles.html' ,context)


def receivedfiles(request):
    if 'eid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('userlogin')
    eid = request.session.get('eid')
    emp = Employee.objects.get(email = eid)
    files = File.objects.filter(Q(current_holder=emp)& Q(status="OPEN"))
    context = {
        'eid' : eid,
        'files':files,
        'emp':emp,
    }

    return render(request, 'receivedfiles.html' ,context)


def filedetails(request, fid):
    if 'eid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('userlogin')
    eid = request.session.get('eid')
    emp = Employee.objects.get(email = eid)
    file = File.objects.get(file_no = fid)
    employees = Employee.objects.all()
    file_movements = FileMovement.objects.filter(file=file)
    context = {
        'eid' : eid,
        'file':file,
        'emp':emp,
        'employees':employees,
        'file_movements':file_movements,
    }
    if request.method == "POST":
        emp_email = request.POST.get('emp_email')
        action = request.POST.get('action')
        remarks = request.POST.get('remarks')
        to_employee = Employee.objects.get(email=emp_email)
        FileMovement.objects.create(
            file=file,
            from_employee=emp,
            to_employee=to_employee,
            action=action,
            remarks=remarks,

        )
        file.current_holder = to_employee
        if action == "CLOSE":
            # A "Close" action should actually close the file, not just log
            # a movement while leaving the file OPEN/IN_PROGRESS forever.
            file.status = "CLOSED"
        elif action in ("FORWARD", "RETURN"):
            # File has moved to another employee but isn't closed yet -
            # mark it IN_PROGRESS so it shows up correctly on the
            # admin dashboard's status chart instead of staying OPEN forever.
            file.status = "IN_PROGRESS"
        file.save()

        # Notify the receiving employee, unless the file is simply being closed
        if action in ("FORWARD", "RETURN"):
            send_file_received_email(to_employee.name, to_employee.email, file.file_no, file.title)

        if action == "CLOSE":
            messages.success(request, "File closed successfully")
        else:
            messages.success(request, f"File {action} to {to_employee.name}")
        return redirect('receivedfiles')
    return render(request, "filedetails.html",context)



def userpass(request):
    if 'eid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('userlogin')
    eid = request.session.get('eid')
    context = {
        'eid' : eid,
    }
    if request.method == "POST":
        oldpwd = request.POST.get('oldpwd')
        newpwd = request.POST.get('newpwd')
        cnfpwd = request.POST.get('cnfpwd')
        emp = LoginInfo.objects.get(username=eid)
        if newpwd !=cnfpwd:
            messages.warning(request, "New password and conform password should be same ")
            return redirect('userpass')
        if oldpwd != emp.password:
            messages.warning(request, "Ols password is incorrect")
            return redirect('userpass')
        if newpwd == emp.password:
            messages.warning(request, "you cannot save old password plaease enter new password")
            return redirect('userpass')
        emp.password = newpwd
        emp.save()
        messages.success(request, "Password changed successfully")
        return redirect('userpass')

        

    return render(request, 'userpass.html' ,context)



def closefile(request, fid):
    if 'eid' not in request.session:
        messages.error(request, " Please login first ")
        return redirect('userlogin')
    eid = request.session.get('eid')
    emp = Employee.objects.get(email = eid)
    file = File.objects.get(file_no = fid)
    file.status = "CLOSED"
    file.save()
    messages.success(request, "File closed successfully")
    return redirect('receivedfiles')



