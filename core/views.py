from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt

from django.contrib.auth import login
from django.contrib import messages
from .models import Item, MpesaTransaction
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from . import mpesa as mpesa_utils
from .forms import SignUpForm


def landing(request):
    lost_count = Item.objects.filter(status='lost').count()
    found_count = Item.objects.filter(status='found').count()
    total_count = Item.objects.count()
    return render(request, 'core/landing.html', {
        'lost_count': lost_count,
        'found_count': found_count,
        'total_count': total_count,
    })


def register(request):
    """Simple registration view using Django's `UserCreationForm`-based `SignUpForm`.
    On success the new user is logged in and redirected to the dashboard.
    """
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome, {user.username}! Your account has been created.')
            return redirect('dashboard')
    else:
        form = SignUpForm()
    return render(request, 'core/register.html', {'form': form})


def portal(request):
    error = None
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        status = request.POST.get('status', 'lost')
        location = request.POST.get('location', '').strip()
        contact = request.POST.get('contact', '').strip()

        if not title or not description or not contact:
            error = 'Please fill in all required fields.'
        else:
            Item.objects.create(
                title=title,
                description=description,
                status=status,
                location=location,
                contact=contact,
            )
            return redirect('portal')

    items = Item.objects.all()
    return render(request, 'core/portal.html', {'items': items, 'error': error})


def dashboard(request):
    items = Item.objects.all()
    lost_items = Item.objects.filter(status='lost')
    found_items = Item.objects.filter(status='found')
    # Notifications: recent items in the last 24 hours
    recent_since = timezone.now() - timedelta(days=1)
    recent_items = Item.objects.filter(created_at__gte=recent_since).order_by('-created_at')[:5]
    notifications_count = recent_items.count()
    
    context = {
        'items': items,
        'lost_items': lost_items,
        'found_items': found_items,
        'total_count': items.count(),
        'lost_count': lost_items.count(),
        'found_count': found_items.count(),
        'recent_items': recent_items,
        'notifications_count': notifications_count,
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def delete_item(request, pk):
    """Delete an Item. Only accessible to logged-in users. Uses POST to confirm deletion."""
    item = get_object_or_404(Item, pk=pk)
    if request.method == 'POST':
        title = item.title
        item.delete()
        messages.success(request, f'Item "{title}" was deleted.')
        return redirect('dashboard')
    # For GET requests, render a small confirmation page (reuse item_detail with notice)
    return render(request, 'core/delete_confirm.html', {'item': item})


def item_detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return render(request, 'core/item_detail.html', {'item': item})


def mpesa_token(request):
    try:
        token = mpesa_utils.get_access_token()
        return JsonResponse({'access_token': token})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_POST
def mpesa_stk_push(request):
    """Expect JSON body with `phone_number`, `amount`, optional `account_reference` and `transaction_desc`."""
    try:
        data = request.POST or request.JSON if hasattr(request, 'JSON') else None
        # accept form-encoded as fallback
        phone = request.POST.get('phone_number') or request.POST.get('phone')
        amount = request.POST.get('amount')
        if not phone or not amount:
            return JsonResponse({'error': 'phone_number and amount are required'}, status=400)

        account_ref = request.POST.get('account_reference', 'LostFound')
        desc = request.POST.get('transaction_desc', 'Payment')
        callback_url = request.build_absolute_uri('/mpesa/callback/')

        resp = mpesa_utils.stk_push(phone, amount, account_ref, desc, callback_url)

        # Record an initial transaction
        MpesaTransaction.objects.create(
            transaction_type=MpesaTransaction.TRANSACTION_STK,
            checkout_request_id=resp.get('CheckoutRequestID'),
            merchant_request_id=resp.get('MerchantRequestID'),
            amount=amount,
            phone_number=phone,
            raw_response=resp,
        )
        return JsonResponse(resp)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def mpesa_callback(request):
    """Safaricom will POST JSON to this endpoint with STK push results."""
    try:
        import json

        body = json.loads(request.body.decode('utf-8') or '{}')
        # Try to find result in common places
        result = body.get('Body', {}).get('stkCallback') or body

        merchant_request_id = None
        checkout_request_id = None
        result_code = None
        result_desc = None
        receipt = None
        amount = None
        phone = None

        if isinstance(result, dict):
            merchant_request_id = result.get('MerchantRequestID') or result.get('merchantRequestID')
            checkout_request_id = result.get('CheckoutRequestID') or result.get('checkoutRequestID')
            result_code = result.get('ResultCode')
            result_desc = result.get('ResultDesc')
            callback_metadata = result.get('CallbackMetadata', {})
            items = callback_metadata.get('Item', []) if isinstance(callback_metadata, dict) else []
            for it in items:
                name = it.get('Name')
                if name == 'MpesaReceiptNumber':
                    receipt = it.get('Value')
                if name == 'Amount':
                    amount = it.get('Value')
                if name == 'PhoneNumber':
                    phone = it.get('Value')

        # Create or update a transaction record
        tx, _ = MpesaTransaction.objects.get_or_create(
            checkout_request_id=checkout_request_id,
            defaults={
                'merchant_request_id': merchant_request_id,
                'amount': amount,
                'phone_number': phone,
                'result_code': result_code,
                'result_desc': result_desc,
                'receipt_number': receipt,
                'raw_response': body,
            }
        )
        # If existed, update fields
        tx.result_code = tx.result_code or result_code
        tx.result_desc = tx.result_desc or result_desc
        tx.receipt_number = tx.receipt_number or receipt
        tx.raw_response = tx.raw_response or body
        tx.save()

        return HttpResponse(status=200)
    except Exception:
        return HttpResponse(status=500)
