from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Appointment, Patient, Payment


class ClinicWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="doctor", password="testpass123")
        self.client.login(username="doctor", password="testpass123")
        Patient.objects.create(PatientID="P001", Name="Asha Sharma", Mobile=9876543210, Age=28)

    def test_dashboard_loads(self):
        response = self.client.get(reverse("doctor_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Doctor Dashboard")

    def test_appointment_booking_creates_payment(self):
        response = self.client.post(
            reverse("book_appointment"),
            {
                "appointmentid": "APT001",
                "patientid": "P001",
                "appointmentdate": date.today(),
                "appointmenttime": time(10, 30),
                "status": "Pending",
                "paymentmode": "Cash",
                "disease": "Fever",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Appointment.objects.filter(AppointmentID="APT001").exists())
        self.assertTrue(Payment.objects.filter(AppointmentID="APT001", Amount=800).exists())

    def test_patient_directory_search(self):
        response = self.client.get(reverse("patient_directory"), {"q": "Asha"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Asha Sharma")
