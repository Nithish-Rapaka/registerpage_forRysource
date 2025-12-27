from django.db import models
from django.core.validators import RegexValidator

class Registration(models.Model):

    YEAR_CHOICES = [
        (1, '1st Year'),
        (2, '2nd Year'),
        (3, '3rd Year'),
        (4, '4th Year'),
    ]

    roll_validator = RegexValidator(
        regex=r'^\d{3}t\d[a-z]\d{2}[a-z0-9]\d$',
        message='Roll number format: 238t1a12a0'
    )

    phone_validator = RegexValidator(
        regex=r'^[6-9]\d{9}$',
        message='Enter a valid 10-digit mobile number'
    )

    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=10, validators=[phone_validator])
    roll_no = models.CharField(max_length=12, unique=True, validators=[roll_validator])
    year = models.IntegerField(choices=YEAR_CHOICES)
    code = models.CharField(max_length=3, unique=True)

    def __str__(self):
        return f"{self.name} ({self.roll_no})"

from django.db import models

class Workshop(models.Model):
    title = models.CharField(max_length=100)
    total_seats = models.PositiveIntegerField(default=50)
    available_seats = models.PositiveIntegerField(default=50)
    is_open = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True) 
    
    def save(self, *args, **kwargs):
        # Auto-sync available seats on first creation
        if not self.pk:
            self.available_seats = self.total_seats
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

