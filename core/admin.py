from django.contrib import admin

from .models import Item


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'location', 'contact', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'description', 'location', 'contact')

from .models import MpesaTransaction


@admin.register(MpesaTransaction)
class MpesaTransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_type', 'amount', 'phone_number', 'result_code', 'receipt_number', 'timestamp')
    list_filter = ('transaction_type', 'result_code', 'timestamp')
    search_fields = ('merchant_request_id', 'checkout_request_id', 'receipt_number', 'phone_number')
