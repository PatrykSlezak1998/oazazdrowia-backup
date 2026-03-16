from django.db import models


class CategoryData(models.Model):
    category = models.CharField(max_length=10)  # E11, I50, N18
    patient_name = models.CharField(max_length=100)
    age = models.IntegerField(null=True, blank=True)
    data = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return f"{self.category} - {self.patient_name}"


# ==========================
# HISTORIA NYHA
# ==========================

class NYHAHistory(models.Model):
    patient = models.ForeignKey(CategoryData, on_delete=models.CASCADE, related_name="nyha_history")
    nyha_level = models.IntegerField()
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.patient.patient_name} - NYHA {self.nyha_level} - {self.added_at}"


# ==========================
# ENTERPRISE REPOZYTORIUM PLIKÓW
# ==========================

class DataFile(models.Model):

    CATEGORY_CHOICES = [
        ('E11', 'E11'),
        ('I50', 'I50'),
        ('N18', 'N18'),
    ]

    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    file = models.FileField(upload_to='imports/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.category} - {self.file.name}"																	
																					

																				
																					






