import base64
import requests
from datetime import datetime
from django.conf import settings


def _env_base():
    return 'https://sandbox.safaricom.co.ke' if getattr(settings, 'MPESA_ENVIRONMENT', 'sandbox') == 'sandbox' else 'https://api.safaricom.co.ke'


def get_access_token():
    # Simulation mode for development/testing
    if getattr(settings, 'MPESA_SIMULATE', False):
        return 'SIMULATED_TOKEN'

    key = getattr(settings, 'MPESA_CONSUMER_KEY', None)
    secret = getattr(settings, 'MPESA_CONSUMER_SECRET', None)
    if not key or not secret:
        raise RuntimeError('MPESA credentials not configured')

    url = f"{_env_base()}/oauth/v1/generate?grant_type=client_credentials"
    resp = requests.get(url, auth=(key, secret))
    resp.raise_for_status()
    return resp.json().get('access_token')


def _timestamp():
    return datetime.utcnow().strftime('%Y%m%d%H%M%S')


def stk_push(phone_number: str, amount: int, account_reference: str, transaction_desc: str, callback_url: str):
    """Initiate STK Push. phone_number must be in format 2547XXXXXXXX or 07XXXXXXXX."""
    # If simulation is enabled, return a fake success response without calling external API
    if getattr(settings, 'MPESA_SIMULATE', False):
        fake = {
            'MerchantRequestID': 'SIM123456789',
            'CheckoutRequestID': 'CHECKOUT123456789',
            'ResponseCode': '0',
            'ResponseDescription': 'Success. Request accepted for processing',
            'CustomerMessage': 'Success. Please complete payment on your phone.'
        }
        return fake

    token = get_access_token()
    shortcode = getattr(settings, 'MPESA_SHORTCODE', None)
    passkey = getattr(settings, 'MPESA_PASSKEY', None)
    if not shortcode or not passkey:
        raise RuntimeError('MPESA shortcode/passkey not configured')

    ts = _timestamp()
    password_str = f"{shortcode}{passkey}{ts}"
    password = base64.b64encode(password_str.encode('utf-8')).decode('utf-8')

    url = f"{_env_base()}/mpesa/stkpush/v1/processrequest"
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }
    payload = {
        'BusinessShortCode': shortcode,
        'Password': password,
        'Timestamp': ts,
        'TransactionType': 'CustomerPayBillOnline',
        'Amount': int(amount),
        'PartyA': phone_number,
        'PartyB': shortcode,
        'PhoneNumber': phone_number,
        'CallBackURL': callback_url,
        'AccountReference': account_reference,
        'TransactionDesc': transaction_desc,
    }
    resp = requests.post(url, json=payload, headers=headers)
    resp.raise_for_status()
    return resp.json()
