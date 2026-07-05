from django.db import models
from django.contrib.auth.models import AbstractUser

class Headquarters(models.Model):
    name = models.CharField(max_length=255, unique=True)
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Headquarters"
        verbose_name_plural = "Headquarters"

    def __str__(self):
        return self.name

class SubHeadquarters(models.Model):
    name = models.CharField(max_length=255)
    headquarters = models.ForeignKey(Headquarters, on_delete=models.CASCADE, related_name='sub_headquarters')
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sub Headquarters"
        verbose_name_plural = "Sub Headquarters"
        unique_together = ('name', 'headquarters')

    def __str__(self):
        return f"{self.name} ({self.headquarters.name})"

class User(AbstractUser):
    class UserType(models.TextChoices):
        SUPER_ADMIN = 'SUPER_ADMIN', 'Super Admin'
        HQ_ADMIN = 'HQ_ADMIN', 'HQ Admin'
        HQ_STAFF = 'HQ_STAFF', 'HQ Staff'
        SUB_HQ_STAFF = 'SUB_HQ_STAFF', 'Sub HQ Staff'
        MR = 'MR', 'Medical Representative'
        DOCTOR = 'DOCTOR', 'Doctor'

    user_type = models.CharField(max_length=20, choices=UserType.choices, default=UserType.SUPER_ADMIN)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=50, blank=True, null=True)
    headquarters = models.ForeignKey(Headquarters, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    sub_headquarters = models.ForeignKey(SubHeadquarters, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')

    def save(self, *args, **kwargs):
        # If user has sub_headquarters, ensure headquarters is also set correctly
        if self.sub_headquarters and not self.headquarters:
            self.headquarters = self.sub_headquarters.headquarters
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.user_type})"

class DoctorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    specialization = models.CharField(max_length=255)
    hospital_name = models.CharField(max_length=255, default='')
    address = models.TextField(default='')
    assigned_mr = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_doctors')

    def __str__(self):
        return f"Profile of Dr. {self.user.username}"

class Visit(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        MISSED = 'MISSED', 'Missed'

    doctor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='visits_as_doctor')
    mr = models.ForeignKey(User, on_delete=models.CASCADE, related_name='visits')
    visit_date = models.DateTimeField()
    purpose = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Visit by {self.mr.username} to {self.doctor.username} on {self.visit_date} ({self.status})"

class DailyReport(models.Model):
    mr = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_reports')
    report_date = models.DateField()
    summary = models.TextField()
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('mr', 'report_date')

    def __str__(self):
        return f"Daily Report by {self.mr.username} on {self.report_date}"
