import csv
import uuid
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .models import Appointment, Patient, Payment, Prescription


NEW_PATIENT_FEE = 800
FOLLOW_UP_FEE = 500


def today():
    return timezone.localdate()


def money(value):
    return float(value or 0)


def login_view(request):
    error = ""

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            if user.username.lower() == "doctor":
                return redirect("doctor_dashboard")
            if user.username.lower() == "reception":
                return redirect("reception_dashboard")
            return redirect("doctor_dashboard")

        error = "Invalid username or password"

    return render(request, "login.html", {"error": error})


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def doctor_dashboard(request):
    current_day = today()
    month_start = current_day.replace(day=1)

    today_appointments = Appointment.objects.filter(AppointmentDate=current_day)
    pending = today_appointments.filter(Status="Pending")
    completed = today_appointments.filter(Status="Completed")

    context = {
        "today_patients": today_appointments.count(),
        "waiting": pending.count(),
        "completed": completed.count(),
        "income": money(Payment.objects.filter(PaymentDate=current_day).aggregate(total=Sum("Amount"))["total"]),
        "monthly_income": money(Payment.objects.filter(PaymentDate__gte=month_start).aggregate(total=Sum("Amount"))["total"]),
        "total": Patient.objects.count(),
        "next_patients": appointment_cards(pending.order_by("AppointmentTime")[:6]),
        "top_diseases": Appointment.objects.values("Disease").annotate(total=Count("AppointmentID")).order_by("-total")[:5],
    }
    return render(request, "doctor_dashboard.html", context)


@login_required
def reception_dashboard(request):
    current_day = today()
    week_start = current_day - timedelta(days=6)

    patients_with_multiple_visits = (
        Appointment.objects.values("PatientID")
        .annotate(visits=Count("AppointmentID"))
        .filter(visits__gt=1)
        .count()
    )
    todays_appointments = Appointment.objects.filter(AppointmentDate=current_day)

    context = {
        "new_cases": Patient.objects.filter(
            PatientID__in=Appointment.objects.filter(AppointmentDate=current_day).values("PatientID")
        ).count(),
        "old_cases": patients_with_multiple_visits,
        "today_payment": money(Payment.objects.filter(PaymentDate=current_day).aggregate(total=Sum("Amount"))["total"]),
        "today_appointments": todays_appointments.count(),
        "pending": todays_appointments.filter(Status="Pending").count(),
        "week_income": money(Payment.objects.filter(PaymentDate__gte=week_start).aggregate(total=Sum("Amount"))["total"]),
        "recent_patients": Patient.objects.order_by("-PatientID")[:6],
    }
    return render(request, "reception_dashboard.html", context)


@login_required
def new_case(request):
    if request.method == "POST":
        patient_id = request.POST.get("patientid", "").strip()

        if Patient.objects.filter(PatientID=patient_id).exists():
            messages.error(request, "Patient ID already exists.")
        else:
            Patient.objects.create(
                PatientID=patient_id,
                Name=request.POST.get("name", "").strip(),
                Mobile=request.POST.get("mobile", "").strip(),
                Gender=request.POST.get("gender", ""),
                Age=request.POST.get("age") or None,
                Weight=request.POST.get("weight") or None,
                Address=request.POST.get("address", "").strip(),
                BloodGroup=request.POST.get("blood", ""),
            )
            messages.success(request, "Patient profile created successfully.")
            return redirect("patient_directory")

    return render(request, "new_case.html")


@login_required
def patient_directory(request):
    query = request.GET.get("q", "").strip()
    patients = Patient.objects.all().order_by("Name")
    if query:
        patients = patients.filter(
            Q(PatientID__icontains=query) | Q(Name__icontains=query) | Q(Mobile__icontains=query)
        )

    return render(request, "patient_directory.html", {"patients": patients[:100], "query": query})


@login_required
def book_appointment(request):
    if request.method == "POST":
        patient_id = request.POST.get("patientid", "").strip()
        patient = Patient.objects.filter(PatientID=patient_id).first()

        if not patient:
            messages.error(request, "Patient ID not found. Please create the patient first.")
            return redirect("book_appointment")

        appointment_id = request.POST.get("appointmentid", "").strip() or f"APT-{uuid.uuid4().hex[:7].upper()}"
        if Appointment.objects.filter(AppointmentID=appointment_id).exists():
            messages.error(request, "Appointment ID already exists.")
            return redirect("book_appointment")

        appointment = Appointment.objects.create(
            AppointmentID=appointment_id,
            PatientID=patient_id,
            AppointmentDate=request.POST.get("appointmentdate"),
            AppointmentTime=request.POST.get("appointmenttime"),
            Status=request.POST.get("status") or "Pending",
            Disease=request.POST.get("disease", "").strip(),
        )

        fee = FOLLOW_UP_FEE if Payment.objects.filter(PatientID=patient_id).exists() else NEW_PATIENT_FEE
        Payment.objects.create(
            PaymentID=f"PAY-{uuid.uuid4().hex[:7].upper()}",
            PatientID=patient_id,
            AppointmentID=appointment.AppointmentID,
            Amount=fee,
            PaymentDate=today(),
            PaymentMode=request.POST.get("paymentmode") or "Cash",
        )
        messages.success(request, f"Appointment booked. Auto fee applied: Rs.{fee}.")
        return redirect("today_appointments")

    return render(request, "book_appointment.html", {"suggested_id": f"APT-{uuid.uuid4().hex[:7].upper()}"})


@login_required
def today_appointments(request):
    selected_date = request.GET.get("date") or str(today())
    status = request.GET.get("status", "")
    appointments = Appointment.objects.filter(AppointmentDate=selected_date).order_by("AppointmentTime")
    if status:
        appointments = appointments.filter(Status=status)

    return render(
        request,
        "today_appointments.html",
        {"appointments": appointment_cards(appointments), "selected_date": selected_date, "status": status},
    )


@login_required
def doctor_today_patients(request):
    patients = Appointment.objects.filter(AppointmentDate=today()).order_by("AppointmentTime")
    return render(request, "doctor_today_patients.html", {"patients": appointment_cards(patients)})


@login_required
def waiting_patients(request):
    patients = Appointment.objects.filter(AppointmentDate=today(), Status="Pending").order_by("AppointmentTime")
    return render(request, "waiting_patients.html", {"patients": appointment_cards(patients)})


@login_required
def complete_patient(request, aid):
    appointment = get_object_or_404(Appointment, AppointmentID=aid)
    appointment.Status = "Completed"
    appointment.save(update_fields=["Status"])
    messages.success(request, "Patient marked as completed.")
    return redirect("doctor_today_patients")


@login_required
def cancel_appointment(request, aid):
    appointment = get_object_or_404(Appointment, AppointmentID=aid)
    appointment.Status = "Cancelled"
    appointment.save(update_fields=["Status"])
    messages.success(request, "Appointment cancelled.")
    return redirect("today_appointments")


@login_required
def payment_page(request):
    query = request.GET.get("q", "").strip()
    payments = Payment.objects.all().order_by("-PaymentDate")
    if query:
        matching_patients = Patient.objects.filter(Name__icontains=query).values_list("PatientID", flat=True)
        payments = payments.filter(Q(PatientID__icontains=query) | Q(PaymentID__icontains=query) | Q(PatientID__in=matching_patients))

    return render(request, "payment_page.html", {"payments": payment_cards(payments[:50]), "query": query})


@login_required
def doctor_payment(request):
    payments = Payment.objects.all().order_by("-PaymentDate")
    context = {
        "payments": payment_cards(payments[:100]),
        "today_payment": money(Payment.objects.filter(PaymentDate=today()).aggregate(total=Sum("Amount"))["total"]),
        "total_paid": Payment.objects.count(),
        "total_records": payments.count(),
    }
    return render(request, "doctor_payment.html", context)


@login_required
def doctor_patients(request):
    patient = None
    history = []
    pid = request.POST.get("patientid", "").strip() if request.method == "POST" else request.GET.get("patientid", "").strip()

    if pid:
        patient = Patient.objects.filter(PatientID=pid).first()
        if not patient:
            messages.error(request, "Patient ID not found.")
        else:
            history = Prescription.objects.filter(PatientID=pid).order_by("-VisitDate")

    if request.method == "POST" and "save" in request.POST and patient:
        Prescription.objects.create(
            PrescriptionID=f"RX-{uuid.uuid4().hex[:7].upper()}",
            PatientID=pid,
            VisitDate=today(),
            Disease=request.POST.get("disease", "").strip(),
            Prescription=request.POST.get("prescription", "").strip(),
            Notes=request.POST.get("notes", "").strip(),
        )
        messages.success(request, "Prescription saved successfully.")
        history = Prescription.objects.filter(PatientID=pid).order_by("-VisitDate")

    return render(request, "doctor_patients.html", {"patient": patient, "history": history})


@login_required
def report_page(request):
    mode = request.GET.get("mode", "monthly")
    current_day = today()

    if mode == "weekly":
        start = current_day - timedelta(days=6)
        payments = Payment.objects.filter(PaymentDate__gte=start)
        labels = [(start + timedelta(days=i)).strftime("%a") for i in range(7)]
        values = []
        for i in range(7):
            day = start + timedelta(days=i)
            values.append(money(payments.filter(PaymentDate=day).aggregate(total=Sum("Amount"))["total"]))
    elif mode == "yearly":
        start = current_day.replace(month=1, day=1)
        payments = Payment.objects.filter(PaymentDate__gte=start)
        labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        values = []
        for month in range(1, 13):
            values.append(money(payments.filter(PaymentDate__month=month).aggregate(total=Sum("Amount"))["total"]))
    #else:
       # start = current_day.replace(day=1)
        #payments = Payment.objects.filter(PaymentDate__gte=start)
        #labels = [str(payment.PaymentDate) for payment in payments.values("PaymentDate").annotate(total=Sum("Amount")).order_by("PaymentDate")]
        #values = [money(row["total"]) for row in payments.values("PaymentDate").annotate(total=Sum("Amount")).order_by("PaymentDate")]

    else:
        start = current_day.replace(day=1)
        payments = Payment.objects.filter(PaymentDate__gte=start)
        rows = payments.values("PaymentDate").annotate(total=Sum("Amount")).order_by("PaymentDate")
        labels = [str(row["PaymentDate"]) for row in rows]
        values = [money(row["total"]) for row in rows]
        disease_rows = Appointment.objects.exclude(Disease__isnull=True).exclude(Disease="").values("Disease").annotate(total=Count("AppointmentID")).order_by("-total")[:8]
        data = [(row["Disease"], row["total"] * FOLLOW_UP_FEE) for row in disease_rows]

    return render(request, "report.html", {"labels": labels, "income": values, "mode": mode, "data": data, "total_income": sum(values)})


@login_required
def export_patients_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="patients.csv"'
    writer = csv.writer(response)
    writer.writerow(["Patient ID", "Name", "Mobile", "Gender", "Age", "Blood Group", "Address"])
    for patient in Patient.objects.order_by("Name"):
        writer.writerow([patient.PatientID, patient.Name, patient.Mobile, patient.Gender, patient.Age, patient.BloodGroup, patient.Address])
    return response


@login_required
def download_report(request, pid):
    patient = Patient.objects.filter(PatientID=pid).first()
    if not patient:
        return HttpResponse("Patient not found", status=404)

    history = Prescription.objects.filter(PatientID=pid).order_by("-VisitDate")
    payments = Payment.objects.filter(PatientID=pid).order_by("-PaymentDate")

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{pid}_clinic_report.pdf"'

    pdf = canvas.Canvas(response, pagesize=A4)
    width, height = A4
    y = height - 50

    pdf.setFillColor(HexColor("#0F766E"))
    pdf.rect(0, height - 95, width, 95, fill=True, stroke=False)
    pdf.setFillColor(HexColor("#FFFFFF"))
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(45, height - 55, "Clinic Automation Report")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(45, height - 75, f"Generated on {today()}")

    y -= 85
    pdf.setFillColor(HexColor("#111827"))
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(45, y, "Patient Details")
    y -= 22
    pdf.setFont("Helvetica", 10)
    for label, value in [
        ("Patient ID", patient.PatientID),
        ("Name", patient.Name),
        ("Mobile", patient.Mobile),
        ("Age/Gender", f"{patient.Age or '-'} / {patient.Gender or '-'}"),
        ("Blood Group", patient.BloodGroup or "-"),
        ("Address", patient.Address or "-"),
    ]:
        pdf.drawString(45, y, f"{label}: {value}")
        y -= 16

    y -= 12
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(45, y, "Prescription History")
    y -= 20
    pdf.setFont("Helvetica", 9)
    for item in history[:12]:
        pdf.drawString(45, y, f"{item.VisitDate} | {item.Disease} | {item.Prescription[:55]}")
        y -= 15
        if item.Notes:
            pdf.drawString(65, y, f"Notes: {item.Notes[:70]}")
            y -= 15
        if y < 90:
            pdf.showPage()
            y = height - 55

    y -= 10
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(45, y, "Payments")
    y -= 20
    pdf.setFont("Helvetica", 9)
    for payment in payments[:10]:
        pdf.drawString(45, y, f"{payment.PaymentDate} | {payment.PaymentID} | Rs.{payment.Amount} | {payment.PaymentMode}")
        y -= 15

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.setFillColor(HexColor("#6B7280"))
    pdf.drawString(45, 35, "Generated by Clinic Automation System")
    pdf.save()
    return response


@login_required
def download_invoice(request, payment_id):
    payment = get_object_or_404(Payment, PaymentID=payment_id)
    patient = Patient.objects.filter(PatientID=payment.PatientID).first()

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{payment.PaymentID}_invoice.pdf"'
    pdf = canvas.Canvas(response, pagesize=A4)
    width, height = A4

    pdf.setFillColor(HexColor("#1D4ED8"))
    pdf.rect(0, height - 100, width, 100, fill=True, stroke=False)
    pdf.setFillColor(HexColor("#FFFFFF"))
    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawString(45, height - 58, "Payment Invoice")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(45, height - 78, "Clinic Automation System")

    y = height - 145
    pdf.setFillColor(HexColor("#111827"))
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(45, y, f"Invoice No: {payment.PaymentID}")
    y -= 25
    pdf.setFont("Helvetica", 11)
    rows = [
        ("Patient", patient.Name if patient else payment.PatientID),
        ("Patient ID", payment.PatientID),
        ("Appointment ID", payment.AppointmentID),
        ("Payment Date", payment.PaymentDate),
        ("Mode", payment.PaymentMode),
        ("Amount", f"Rs.{payment.Amount}"),
    ]
    for label, value in rows:
        pdf.drawString(45, y, f"{label}: {value}")
        y -= 22

    pdf.setFont("Helvetica-Bold", 18)
    pdf.setFillColor(HexColor("#047857"))
    pdf.drawString(45, y - 20, f"Total Paid: Rs.{payment.Amount}")
    pdf.save()
    return response


def appointment_cards(appointments):
    patient_map = {patient.PatientID: patient for patient in Patient.objects.filter(PatientID__in=[a.PatientID for a in appointments])}
    cards = []
    for appointment in appointments:
        patient = patient_map.get(appointment.PatientID)
        cards.append(
            {
                "AppointmentID": appointment.AppointmentID,
                "PatientID": appointment.PatientID,
                "Name": patient.Name if patient else "Unknown",
                "Age": patient.Age if patient else "-",
                "Mobile": patient.Mobile if patient else "-",
                "Disease": appointment.Disease,
                "AppointmentDate": appointment.AppointmentDate,
                "AppointmentTime": appointment.AppointmentTime,
                "Time": appointment.AppointmentTime,
                "Status": appointment.Status,
            }
        )
    return cards


def payment_cards(payments):
    patient_map = {patient.PatientID: patient for patient in Patient.objects.filter(PatientID__in=[p.PatientID for p in payments])}
    cards = []
    for payment in payments:
        patient = patient_map.get(payment.PatientID)
        cards.append(
            {
                "PaymentID": payment.PaymentID,
                "PatientID": payment.PatientID,
                "Name": patient.Name if patient else "Unknown",
                "Amount": payment.Amount,
                "PaymentDate": payment.PaymentDate,
                "PaymentMode": payment.PaymentMode,
            }
        )
    return cards
