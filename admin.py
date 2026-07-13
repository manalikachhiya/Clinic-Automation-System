from django.contrib import admin

from .models import Appointment, Patient, Payment, Prescription


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("PatientID", "Name", "Mobile", "Gender", "Age", "BloodGroup")
    search_fields = ("PatientID", "Name", "Mobile")
    list_filter = ("Gender", "BloodGroup")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("AppointmentID", "PatientID", "AppointmentDate", "AppointmentTime", "Status", "Disease")
    search_fields = ("AppointmentID", "PatientID", "Disease")
    list_filter = ("Status", "AppointmentDate")
    ordering = ("-AppointmentDate", "AppointmentTime")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("PaymentID", "PatientID", "AppointmentID", "Amount", "PaymentDate", "PaymentMode")
    search_fields = ("PaymentID", "PatientID", "AppointmentID")
    list_filter = ("PaymentMode", "PaymentDate")


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ("PrescriptionID", "PatientID", "VisitDate", "Disease")
    search_fields = ("PrescriptionID", "PatientID", "Disease", "Prescription")
    list_filter = ("VisitDate",)
