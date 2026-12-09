"""Runtime workers for the existing BRFN BPMN. No automatic producer corrections."""
import asyncio
import json
import math
import os
import sqlite3
from pathlib import Path

from camunda_orchestration_sdk import (
    CamundaAsyncClient, ConnectedJobContext, MessagePublicationRequest,
    MessagePublicationRequestVariables, WorkerConfig,
)

PRODUCT_FIELDS = (
    'productName', 'productDescription', 'productCategory', 'category',
    'productPrice', 'stockQuantity', 'organicClaimed', 'organicCertificateNumber',
    'farmOrigin', 'availabilityStart', 'availabilityEnd', 'harvestDate',
    'bestBeforeDate', 'producerEmail', 'allergenStatus', 'allergens',
    'crossContaminationInfo', 'unitOfMeasurement', 'producerId',
)
PREFIX = 'brfn-s3-'
DB = Path(os.getenv('BRFN_DB', 'brfn.sqlite3'))


def listing_id(data):
    value = str(data.get('listingId') or '').strip()
    if not value:
        raise ValueError('Missing listingId')
    return value


def product_payload(data):
    return {key: data[key] for key in PRODUCT_FIELDS if key in data}


def validation_errors(data):
    errors = []
    for field in ('productName', 'productDescription'):
        if not isinstance(data.get(field), str) or not data[field].strip():
            errors.append(f'{field} is required')
    price, stock = data.get('productPrice'), data.get('stockQuantity')
    if type(price) not in (int, float) or not math.isfinite(price) or price <= 0:
        errors.append('Price must be positive')
    if type(stock) not in (int, float) or not math.isfinite(stock) or stock < 0 or not float(stock).is_integer():
        errors.append('Stock must be a non-negative whole number')
    organic = data.get('organicClaimed', False)
    if type(organic) is not bool:
        errors.append('Organic claim must be a boolean')
    elif organic and not str(data.get('organicCertificateNumber') or '').strip():
        errors.append('Organic certificate number is required')
    return errors


async def send(job, name, payload):
    await job.client.publish_message(data=MessagePublicationRequest(
        name=PREFIX + name, correlation_key=listing_id(payload),
        time_to_live=300000,
        variables=MessagePublicationRequestVariables.from_dict(payload),
    ))


async def send_product_listing(job):
    data = job.variables.to_dict()
    key = getattr(job, 'process_instance_key', None)
    if not data.get('listingId') and key is None:
        raise ValueError('Missing process instance key')
    lid = data.get('listingId') or f'BRFN-{key}'
    await send(job, 'product-listing-submitted', {**product_payload(data), 'listingId': lid})
    return {'listingId': lid}


async def validate_product(job):
    data = job.variables.to_dict()
    errors = validation_errors(data)
    return {'productValid': not errors, 'validationErrors': errors,
            'organicClaimed': data.get('organicClaimed', False)}


async def request_product_correction(job):
    data = job.variables.to_dict()
    await send(job, 'product-correction-request', {
        **product_payload(data), 'listingId': listing_id(data),
        'validationErrors': data.get('validationErrors', []),
    })
    return {'correctionRequested': True}


async def submit_corrected_product(job):
    data = job.variables.to_dict()
    await send(job, 'corrected-product-details', {**product_payload(data), 'listingId': listing_id(data)})
    return {}


async def request_organic_verification(job):
    data = job.variables.to_dict()
    await send(job, 'organic-verification-request', {
        'listingId': listing_id(data), 'organicCertificateNumber': data.get('organicCertificateNumber', ''),
        'productName': data.get('productName', ''),
    })
    return {'organicVerificationPending': True}


async def check_organic_certification(job):
    data = job.variables.to_dict()
    # Explicit sandbox registry; replace with a real verification adapter later.
    registry = Path(os.getenv('BRFN_CERTIFICATES', 'sandbox_certificates.json'))
    certificates = json.loads(registry.read_text(encoding='utf-8'))
    if not isinstance(certificates, list) or not all(isinstance(x, str) for x in certificates):
        raise ValueError('Certificate registry must be a JSON list of strings')
    certificate = str(data.get('organicCertificateNumber') or '').strip()
    return {'certificateValid': bool(certificate) and certificate in certificates}


async def finish_organic_verification(job):
    data = job.variables.to_dict()
    await send(job, 'organic-verification-result', {
        'listingId': listing_id(data), 'certificateValid': data['certificateValid'],
    })
    return {}


async def request_certificate_correction(job):
    data = job.variables.to_dict()
    await send(job, 'certificate-correction-request', {
        'listingId': listing_id(data), 'organicCertificateNumber': data.get('organicCertificateNumber', ''),
        'productName': data.get('productName', ''),
    })
    return {'certificateCorrectionRequested': True}


async def submit_corrected_certificate(job):
    data = job.variables.to_dict()
    await send(job, 'corrected-certificate-details', {
        'listingId': listing_id(data), 'organicCertificateNumber': data.get('organicCertificateNumber', ''),
    })
    return {}


def store_listing(data, status):
    with sqlite3.connect(DB) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS listings (listing_id TEXT PRIMARY KEY, status TEXT NOT NULL, product_json TEXT NOT NULL)')
        conn.execute('INSERT INTO listings VALUES (?, ?, ?) ON CONFLICT(listing_id) DO UPDATE SET status=excluded.status, product_json=excluded.product_json',
                     (listing_id(data), status, json.dumps(product_payload(data))))


async def publish_product(job):
    data = job.variables.to_dict()
    if validation_errors(data) or (data.get('organicClaimed') and data.get('certificateValid') is not True):
        raise ValueError('Refusing to publish an unvalidated product')
    store_listing(data, 'PUBLISHED')
    return {'listingStatus': 'PUBLISHED', 'organicVerificationPending': False}


async def handle_verification_timeout(job):
    data = job.variables.to_dict()
    store_listing(data, 'PENDING_VERIFICATION')
    return {'verificationTimedOut': True, 'organicVerificationPending': True,
            'listingStatus': 'PENDING_VERIFICATION'}


async def notify_producer_verification_timeout(job):
    data = job.variables.to_dict()
    # Durable manual-follow-up queue; does not pretend an email was delivered.
    with sqlite3.connect(DB) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS notification_outbox (listing_id TEXT PRIMARY KEY, message TEXT NOT NULL, status TEXT NOT NULL)')
        conn.execute('INSERT OR IGNORE INTO notification_outbox VALUES (?, ?, ?)',
                     (listing_id(data), 'Organic verification timed out; listing not published.', 'PENDING'))
    return {'producerNotificationStatus': 'MANUAL_FOLLOWUP_REQUIRED'}


WORKERS = {
    'send-product-listing': send_product_listing,
    PREFIX + 'validate-product': validate_product,
    PREFIX + 'request-product-correction': request_product_correction,
    PREFIX + 'submit-corrected-product-details': submit_corrected_product,
    PREFIX + 'send-organic-verification-request': request_organic_verification,
    PREFIX + 'check-organic-certification': check_organic_certification,
    PREFIX + 'finish-organic-verification': finish_organic_verification,
    PREFIX + 'request-certificate-correction': request_certificate_correction,
    'send-corrected-certificate-details': submit_corrected_certificate,
    PREFIX + 'publish-product': publish_product,
    'handle-certification-timeout': handle_verification_timeout,
    PREFIX + 'notify-producer-verification-timeout': notify_producer_verification_timeout,
}


async def main():
    async with CamundaAsyncClient(configuration={'CAMUNDA_LOAD_ENVFILE': 'true'}) as client:
        for job_type, callback in WORKERS.items():
            client.create_job_worker(config=WorkerConfig(job_type=job_type, job_timeout_milliseconds=30000), callback=callback)
        print(f'Listening for {len(WORKERS)} job types', flush=True)
        await client.run_workers()


if __name__ == '__main__':
    asyncio.run(main())
