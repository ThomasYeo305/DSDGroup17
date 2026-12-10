"""BRFN inventory workers. Use only with the group's authorised cluster.
Shares listings schema with product_listing_workers.py; no automatic corrections.
"""
import asyncio
import json
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from camunda_orchestration_sdk import (CamundaAsyncClient, MessagePublicationRequest,
    MessagePublicationRequestVariables, WorkerConfig)

DB = Path(os.getenv('BRFN_DB', str(Path(__file__).resolve().with_name('brfn.sqlite3')))).resolve()
FIELDS = ('listingId', 'productName', 'stockQuantity', 'availabilityStartDate', 'availabilityEndDate')

def today():
    return datetime.now(ZoneInfo('Europe/London')).date()

def connect():
    return sqlite3.connect(f'{DB.resolve().as_uri()}?mode=rw', uri=True, timeout=15)

def payload(data):
    return {k: data.get(k) for k in FIELDS}

def update_id(data):
    value = data.get('inventoryUpdateId')
    if not value:
        raise ValueError('Missing inventoryUpdateId')
    return str(value)

def quantity(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError('Stock must be a non-negative whole number')
    try:
        from decimal import Decimal
        n = Decimal(str(value))
        if not n.is_finite() or n < 0 or n != n.to_integral_value() or n > 9007199254740991:
            raise ValueError()
        return int(n)
    except (ArithmeticError, ValueError):
        raise ValueError('Stock must be a non-negative whole number') from None

def day(value):
    if not isinstance(value, str):
        raise ValueError('Dates must be YYYY-MM-DD')
    d = date.fromisoformat(value.strip())
    if d.isoformat() != value.strip():
        raise ValueError('Dates must be YYYY-MM-DD')
    return d

def normalize(data):
    errors = []
    result = payload(data)
    lid = data.get('listingId')
    if not isinstance(lid, str) or not lid.strip():
        errors.append('Listing ID is required')
    else:
        result['listingId'] = lid.strip()
    name = data.get('productName')
    if not isinstance(name, str) or not name.strip():
        errors.append('Product name is required')
    else:
        result['productName'] = name.strip()
    try:
        result['stockQuantity'] = quantity(data.get('stockQuantity'))
    except ValueError as exc:
        errors.append(str(exc))
    try:
        start, end = day(data.get('availabilityStartDate')), day(data.get('availabilityEndDate'))
        if start > end:
            errors.append('Start date must not be after end date')
        result.update(availabilityStartDate=start.isoformat(), availabilityEndDate=end.isoformat())
    except ValueError:
        errors.append('Enter valid dates in YYYY-MM-DD format')
    return result, errors

def published(conn):
    return [(lid, json.loads(raw)) for lid, raw in conn.execute("SELECT listing_id, product_json FROM listings WHERE status = 'PUBLISHED'")]

def find_product(conn, lid):
    row = conn.execute("SELECT listing_id, product_json FROM listings WHERE listing_id = ? AND status = 'PUBLISHED'", (lid,)).fetchone()
    if row is None:
        raise ValueError('No published product matches this listing ID')
    return row[0], json.loads(row[1])

async def load_inventory(job):
    data = job.variables.to_dict()
    lid = str(data.get('listingId') or '').strip()
    with connect() as conn:
        lid, product = find_product(conn, lid)
    return {'listingId': lid, 'productName': product.get('productName'),
            'stockQuantity': product.get('stockQuantity'),
            'availabilityStartDate': product.get('availabilityStartDate') or product.get('availabilityStart'),
            'availabilityEndDate': product.get('availabilityEndDate') or product.get('availabilityEnd')}

def availability_result(p, as_of):
    stock = quantity(p.get('stockQuantity'))
    start, end = day(p.get('availabilityStartDate')), day(p.get('availabilityEndDate'))
    if start > end:
        raise ValueError('Start date must not be after end date')
    if stock == 0:
        return False, 'Out of stock'
    if as_of < start:
        return False, 'Season has not started'
    if as_of > end:
        return False, 'Season has ended'
    return True, 'In season and in stock'

def available(p, as_of):
    return availability_result(p, as_of)[0]

def seasonal_products(conn):
    return [(lid, {**p, 'availabilityStartDate': p.get('availabilityStartDate') or p.get('availabilityStart'), 'availabilityEndDate': p.get('availabilityEndDate') or p.get('availabilityEnd')}) for lid, p in published(conn) if (p.get('availabilityStartDate') or p.get('availabilityStart')) and (p.get('availabilityEndDate') or p.get('availabilityEnd'))]

def set_availability(p, flag):
    p['productAvailable'] = flag
    p['availabilityStatus'] = 'AVAILABLE' if flag else 'UNAVAILABLE'
    p['productStatus'] = p['availabilityStatus']

def save(conn, lid, p):
    cur = conn.execute("UPDATE listings SET product_json = ? WHERE listing_id = ? AND status = 'PUBLISHED'", (json.dumps(p), lid))
    if cur.rowcount != 1:
        raise ValueError('Published listing no longer exists')

async def send(job, name, data):
    await job.client.publish_message(data=MessagePublicationRequest(name=name, correlation_key=update_id(data), time_to_live=300000, message_id=f"{name}-{job.job_key}", variables=MessagePublicationRequestVariables.from_dict(data)))

async def submit(job):
    d = job.variables.to_dict()
    key = getattr(job, 'process_instance_key', None)
    if key is None and not d.get('inventoryUpdateId'):
        raise ValueError('Missing process instance key')
    uid = d.get('inventoryUpdateId') or f'INV-{key}'
    await send(job, 'g17-InventoryUpdateReceived', {**payload(d), 'inventoryUpdateId': uid})
    return {'inventoryUpdateId': uid}

async def validate(job):
    d = job.variables.to_dict()
    normalized, errors = normalize(d)
    lid = normalized.get('listingId')
    if not errors:
        try:
            with connect() as conn:
                lid, product = find_product(conn, normalized['listingId'])
                if str(product.get('productName', '')).strip() != normalized['productName']:
                    raise ValueError('Product name does not match listing ID')
        except ValueError as exc:
            errors.append(str(exc))
    return {**(normalized if not errors else {}), 'inventoryValid': not errors,
            'validationErrors': errors, 'validationError': '; '.join(errors), 'correctionReason': '; '.join(errors), 'listingId': lid}

async def request_correction(job):
    d = job.variables.to_dict()
    await send(job, 'g17-CorrectionRequest', {**payload(d), 'inventoryUpdateId': update_id(d), 'correctionReason': d.get('correctionReason', '')})
    return {'correctionRequested': True}

async def resubmit(job):
    d = job.variables.to_dict()
    await send(job, 'g17-CorrectedInventoryInformationReceived', {**payload(d), 'inventoryUpdateId': update_id(d)})
    return {}

async def retrieve(job):
    with connect() as conn:
        ids = [lid for lid, _ in seasonal_products(conn)]
    return {'seasonalBatch': True, 'seasonalListingIds': ids}

async def check(job):
    d = job.variables.to_dict()
    if d.get('seasonalBatch') is True:
        with connect() as conn:
            results = [{'listingId': lid, 'productAvailable': available(p, today())} for lid, p in seasonal_products(conn)]
        # Existing BPMN has a single boolean gateway for the entire batch.
        # It is a summary only; each product is persisted independently below.
        return {'seasonalResults': results, 'productAvailable': any(r['productAvailable'] for r in results)}
    flag, reason = availability_result(d, today())
    return {'productAvailable': flag, 'availabilityReason': reason}

async def mark_available(job):
    return {'availabilityStatus': 'AVAILABLE', 'productStatus': 'AVAILABLE'}

async def mark_unavailable(job):
    return {'availabilityStatus': 'UNAVAILABLE', 'productStatus': 'UNAVAILABLE'}

async def update_inventory(job):
    d = job.variables.to_dict()
    normalized, errors = normalize(d)
    if errors or d.get('inventoryValid') is not True:
        raise ValueError('Refusing invalid inventory update')
    with connect() as conn:
        conn.execute('BEGIN IMMEDIATE')
        lid, p = find_product(conn, normalized['listingId'])
        if lid != d.get('listingId'):
            raise ValueError('Product identity changed since validation')
        p.update({k: normalized[k] for k in FIELDS if k not in ('productName', 'listingId')})
        # Keep listing publication status distinct from stock availability.
        flag = available(p, today())
        set_availability(p, flag)
        save(conn, lid, p)
    print(f'Committed inventory {lid}: {p["stockQuantity"]}, {p["availabilityStatus"]}; DB={DB}', flush=True)
    return {'inventoryUpdated': True, 'productAvailable': flag, 'availabilityStatus': p['availabilityStatus'], 'productStatus': p['availabilityStatus']}

async def confirmation(job):
    d = job.variables.to_dict()
    if d.get('inventoryUpdated') is not True:
        raise ValueError('Inventory not persisted')
    await send(job, 'g17-UpdateConfirmation', {**payload(d), 'inventoryUpdateId': update_id(d), 'inventoryUpdated': True, 'productAvailable': d['productAvailable'], 'availabilityStatus': d['availabilityStatus'], 'productStatus': d['availabilityStatus'], 'inventoryConfirmationSent': True})
    return {'confirmationSent': True, 'inventoryConfirmationSent': True}

async def seasonal_update(job):
    # Re-read current stock and dates inside transaction, rather than overwrite
    # an inventory change made after the daily check started.
    results = []
    with connect() as conn:
        conn.execute('BEGIN IMMEDIATE')
        for lid, p in seasonal_products(conn):
            flag = available(p, today())
            set_availability(p, flag)
            save(conn, lid, p)
            results.append({'listingId': lid, 'productAvailable': flag})
    print(f'Committed seasonal checks: {len(results)}; DB={DB}', flush=True)
    return {'seasonalResults': results, 'seasonalUpdatedCount': len(results)}

WORKERS = {
    'g17-load-inventory': load_inventory,
    'g17-submit-inventory-details': submit,
    'g17-validate-inventory': validate,
    'g17-send-inventory-correction-request': request_correction,
    'g17-resubmit-inventory-update': resubmit,
    'g17-check-availability': check,
    'g17-set-product-available': mark_available,
    'g17-set-product-unavailable': mark_unavailable,
    'g17-update-inventory': update_inventory,
    'g17-send-inventory-update-confirmation': confirmation,
    'g17-retrieve-products': retrieve,
    'g17-update-product-catalogue-and-inventory': seasonal_update,
}

async def main():
    with connect() as conn:
        conn.execute('SELECT listing_id, status, product_json FROM listings LIMIT 1')
    print(f'Inventory database: {DB}', flush=True)
    async with CamundaAsyncClient(configuration={'CAMUNDA_LOAD_ENVFILE': 'true'}) as client:
        for job_type, callback in WORKERS.items():
            client.create_job_worker(config=WorkerConfig(job_type=job_type, job_timeout_milliseconds=30000), callback=callback)
        print(f'Listening for {len(WORKERS)} inventory job types', flush=True)
        await client.run_workers()

if __name__ == '__main__':
    asyncio.run(main())
