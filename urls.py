from django.contrib import admin
from django.urls import path
from accounts import views

urlpatterns = [
    path('admin/', admin.site.urls),

    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('reception/', views.reception_dashboard, name='reception_dashboard'),
    path('new-case/', views.new_case, name='new_case'),
    path('patients/', views.patient_directory, name='patient_directory'),
    path('patients/export/', views.export_patients_csv, name='export_patients_csv'),
    path('book-appointment/', views.book_appointment, name='book_appointment'),
    path('today-appointments/', views.today_appointments, name='today_appointments'),
    path('payment-page/', views.payment_page, name='payment_page'),
    path('invoice/<str:payment_id>/', views.download_invoice, name='download_invoice'),

    path('doctor-today-patients/', views.doctor_today_patients, name='doctor_today_patients'),
    path('complete-patient/<str:aid>/', views.complete_patient, name='complete_patient'),
    path('cancel-appointment/<str:aid>/', views.cancel_appointment, name='cancel_appointment'),
    path('waiting-patients/', views.waiting_patients, name='waiting_patients'),
    path('download-report/<str:pid>/', views.download_report, name='download_report'),
    path('doctor-patients/', views.doctor_patients, name='doctor_patients'),
    path('doctor-payment/', views.doctor_payment, name='doctor_payment'),
    path('report/', views.report_page, name='report_page'),
]
