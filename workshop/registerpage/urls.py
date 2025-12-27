from django.urls import path
from . import views

urlpatterns = [
    # Public routes
    path("", views.home, name="home"),
    path("register/", views.register_page, name="register_page"),
    path("success/", views.success, name="success"),

    # Admin UI routes
    path("admin-ui/login/", views.admin_login, name="admin_login"),
    path("admin-ui/dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-ui/students/", views.admin_students, name="admin_students"),
    path("admin-ui/logout/", views.admin_logout, name="admin_logout"),
    path(
    "admin-ui/students/delete/<int:student_id>/",
    views.admin_delete_student,
    name="admin_delete_student"
),
]
