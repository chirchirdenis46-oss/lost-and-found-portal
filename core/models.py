from django.db import models

class Item(models.Model):
    STATUS_LOST = 'lost'
    STATUS_FOUND = 'found'
    STATUS_CHOICES = [
        (STATUS_LOST, 'Lost'),
        (STATUS_FOUND, 'Found'),
    ]

    title = models.CharField(max_length=120)
    description = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_LOST)
    location = models.CharField(max_length=140, blank=True)
    contact = models.CharField(max_length=140)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"

class MpesaTransaction(models.Model):
    TRANSACTION_STK = 'stk'
    TRANSACTION_B2C = 'b2c'
    TRANSACTION_CHOICES = [
        (TRANSACTION_STK, 'STK Push'),
        (TRANSACTION_B2C, 'B2C'),
    ]

    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_CHOICES, default=TRANSACTION_STK)
    merchant_request_id = models.CharField(max_length=100, blank=True, null=True)
    checkout_request_id = models.CharField(max_length=100, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    result_code = models.IntegerField(blank=True, null=True)
    result_desc = models.TextField(blank=True, null=True)
    receipt_number = models.CharField(max_length=100, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    raw_response = models.JSONField(blank=True, null=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"Mpesa {self.transaction_type} {self.amount} to {self.phone_number} ({self.result_code})"
