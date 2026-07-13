from django.db import models

class Patient(models.Model):
    PatientID = models.CharField(max_length=50, primary_key=True)
    Name = models.CharField(max_length=100)
    Mobile = models.BigIntegerField()
    Gender = models.CharField(max_length=10, null=True, blank=True)
    Age = models.IntegerField(null=True, blank=True)
    Weight = models.FloatField(null=True, blank=True)
    Address = models.CharField(max_length=250, null=True, blank=True)
    BloodGroup = models.CharField(max_length=10, null=True, blank=True)

    class Meta:
        db_table = 'patient'

    def __str__(self):
        return f"{self.PatientID} - {self.Name}"

class Appointment(models.Model):
    AppointmentID = models.CharField(max_length=50, primary_key=True)
    PatientID = models.CharField(max_length=50)
    AppointmentDate = models.DateField()
    AppointmentTime = models.TimeField()
    Status = models.CharField(max_length=20)
    Disease = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        db_table = 'Appointments'

    def __str__(self):
        return self.AppointmentID    
    
class Payment(models.Model):
    PaymentID = models.CharField(max_length=50, primary_key=True)
    PatientID = models.CharField(max_length=50)
    AppointmentID = models.CharField(max_length=50)
    Amount = models.FloatField()
    PaymentDate = models.DateField()
    PaymentMode = models.CharField(max_length=20)

    class Meta:
        db_table = 'Payment'   

    def __str__(self):
        return f"{self.PaymentID} - {self.PatientID}"


class Prescription(models.Model):
    PrescriptionID = models.CharField(max_length=50, primary_key=True)
    PatientID = models.CharField(max_length=50)
    VisitDate = models.DateField()
    Disease = models.CharField(max_length=200)
    Prescription = models.TextField()
    Notes = models.TextField()

    class Meta:
        db_table = "Prescription"         

    def __str__(self):
        return f"{self.PrescriptionID} - {self.PatientID}"
