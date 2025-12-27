from django.shortcuts import render, redirect
from django.db import transaction
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.db.models import Q
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from .models import Registration, Workshop
import re, string, random


# =========================
# Helper functions
# =========================

def register_workshop(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        roll_no = request.POST.get("roll_no")
        year = request.POST.get("year")
        code = request.POST.get("code")

        # Check workshop availability
        workshop = Workshop.objects.filter(is_open=True, is_active=True).first()

        if not workshop or workshop.available_seats == 0:
            return render(request, "closed.html")

        # Save registration
        registration = Registration.objects.create(
            name=name,
            email=email,
            phone=phone,
            roll_no=roll_no,
            year=year,
            code=code
        )

        # Reduce seat count
        workshop.available_seats -= 1
        workshop.save()

        # Email content
        subject = "Workshop Registration Successful"

        html_content = render_to_string(
            "emails/registration_mail.html",
            {
                "name": name,
                "roll_no": roll_no,
                "year": dict(Registration.YEAR_CHOICES).get(int(year)),
                "code": code,
            }
        )

        email_msg = EmailMultiAlternatives(
            subject=subject,
            body="Your registration was successful",
            from_email=settings.EMAIL_HOST_USER,
            to=[email],
        )

        email_msg.attach_alternative(html_content, "text/html")
        email_msg.send()

        return render(request, "success.html", {"name": name})

    return render(request, "register.html")



def generate_unique_code():
    chars = string.ascii_uppercase + string.digits
    while True:
        code = ''.join(random.choices(chars, k=3))
        if not Registration.objects.filter(code=code).exists():
            return code


def staff_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden("Access denied")
        return view_func(request, *args, **kwargs)
    return wrapper


# =========================
# Public Views
# =========================

def home(request):
    return render(request, "base.html")


def register_page(request):
    workshop = Workshop.objects.filter(is_active=True).first()

    if not workshop:
        return render(request, "register.html", {
            "error": "Workshop not configured. Please contact admin."
        })

    if not workshop.is_open:
        return render(request, "register.html", {
            "available_seats": workshop.available_seats,
            "error": "Registration is currently closed"
        })

    if workshop.available_seats <= 0:
        workshop.is_open = False
        workshop.save()
        return render(request, "register.html", {
            "available_seats": 0,
            "error": "Seats Full"
        })

    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        roll_no = request.POST.get("roll_no")
        year = request.POST.get("year")

        roll_pattern = r'^\d{3}[tT]\d[aA]12(?:0[1-9]|[1-9][0-9]|[a-dA-D][0-9])$'
        if not re.match(roll_pattern, roll_no):
            return render(request, "register.html", {
                "available_seats": workshop.available_seats,
                "error": "Invalid Roll Number format"
            })

        if not year:
            return render(request, "register.html", {
                "available_seats": workshop.available_seats,
                "error": "Please select Year"
            })

        if Registration.objects.filter(email=email).exists():
            return render(request, "register.html", {
                "available_seats": workshop.available_seats,
                "error": "Email already registered"
            })

        if Registration.objects.filter(roll_no=roll_no).exists():
            return render(request, "register.html", {
                "available_seats": workshop.available_seats,
                "error": "Roll number already registered"
            })

        code = generate_unique_code()

        # =========================
        # Save Data (Atomic)
        # =========================
        with transaction.atomic():
            Registration.objects.create(
                name=name,
                email=email,
                phone=phone,
                roll_no=roll_no,
                year=int(year),
                code=code
            )

            workshop.available_seats -= 1
            workshop.save()

            if workshop.available_seats <= 0:
                workshop.is_open = False
                workshop.save()

        # =========================
        # Send Confirmation Email
        # =========================
        subject = "Workshop Registration Successful"

        html_content = render_to_string(
            "emails/registration_mail.html",
            {
                "name": name,
                "roll_no": roll_no,
                "year": dict(Registration.YEAR_CHOICES).get(int(year)),
                "code": code,
                "workshop": workshop.title,
            }
        )

        email_msg = EmailMultiAlternatives(
            subject=subject,
            body="Your workshop registration was successful",
            from_email=settings.EMAIL_HOST_USER,
            to=[email],
        )

        email_msg.attach_alternative(html_content, "text/html")
        email_msg.send()

        request.session["reg_code"] = code
        return redirect("success")

    return render(request, "register.html", {
        "available_seats": workshop.available_seats
    })



def success(request):
    code = request.session.get("reg_code")

    if not code:
        return redirect("register_page")

    return render(request, "success.html", {"code": code})


# =========================
# Admin Authentication
# =========================

def admin_login(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user and user.is_staff:
            login(request, user)
            return redirect("admin_dashboard")

        return render(request, "admin_ui/login.html", {
            "error": "Invalid admin credentials"
        })

    return render(request, "admin_ui/login.html")


@login_required(login_url="admin_login")
@staff_required
def admin_logout(request):
    logout(request)
    return redirect("admin_login")


# =========================
# Admin UI Views
# =========================

@login_required(login_url="admin_login")
@staff_required
def admin_dashboard(request):
    workshop = Workshop.objects.filter(is_active=True).first()

    if not workshop:
        return render(request, "admin_ui/dashboard.html", {
            "error": "Workshop not configured"
        })

    if request.method == "POST":
        workshop.total_seats = int(request.POST.get("total_seats"))
        workshop.available_seats = int(request.POST.get("available_seats"))
        workshop.is_open = True if request.POST.get("is_open") == "on" else False
        workshop.save()

        return redirect("admin_dashboard")

    registered_count = workshop.total_seats - workshop.available_seats

    return render(request, "admin_ui/dashboard.html", {
        "workshop": workshop,
        "registered_count": registered_count,
    })


@login_required(login_url="admin_login")
@staff_required
def admin_students(request):
    query = request.GET.get("q")

    students = Registration.objects.all().order_by("-id")

    if query:
        students = students.filter(
            Q(name__icontains=query) |
            Q(code__icontains=query)
        )

    return render(request, "admin_ui/students.html", {
        "students": students,
        "query": query
    })

@login_required(login_url="admin_login")
@staff_required
def admin_delete_student(request, student_id):
    student = Registration.objects.filter(id=student_id).first()

    if not student:
        return redirect("admin_students")

    # OPTIONAL: restore seat when deleting
    workshop = Workshop.objects.filter(is_active=True).first()
    if workshop:
        workshop.available_seats += 1
        workshop.save()

    student.delete()
    return redirect("admin_students")