
"""BRFN Sprint 3 workers for Product Listing and Validation.

Assessment simulation: producer corrections, product publication, and notifications
are not connected to real producer accounts, a database, or an email service.
"""

import argparse
import asyncio
import json
import math
import uuid
from pathlib import Path

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    ConnectedJobContext,
    MessageCorrelationRequest,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
    WorkerConfig,
)

try:
    from camunda_orchestration_sdk import MessageCorrelationRequestVariables
except ImportError:
    MessageCorrelationRequestVariables = MessagePublicationRequestVariables


# Must match the message names on the deployed Marketplace and OCVS BPMNs.
VERIFY_REQUEST_MESSAGE = "brfn-s3-organic-verification-request"
VERIFY_RESULT_MESSAGE = "brfn-s3-organic-verification-result"
CERTIFICATE_CORRECTION_MESSAGE = "brfn-s3-corrected-certificate-details"

# Support both known catch-event names; only one can correlate.
PRODUCT_CORRECTION_NAMES = (
    "brfn-s3-corrected-product-details",
    "corrected-product-details",
)

# Test-only producer simulation flags.
SIMULATE_PRODUCT_CORRECTION = True
SIMULATE_CERTIFICATE_CORRECTION = True

# Retain scheduled correlation tasks while service jobs finish.
_pending_correlations: set[asyncio.Task] = set()


def _listing_id(data: dict) -> str:
    value = str(data.get("listingId") or "").strip()

    if not value:
        raise ValueError("Missing process variable 'listingId'")

    return value


def _correction_payload(data: dict) -> dict | None:
    if not SIMULATE_PRODUCT_CORRECTION or data.get("simulateProductCorrection") is False:
        return None

    corrected_price = data.get("correctedProductPrice")

    if corrected_price is None:
        return None

    if (
        type(corrected_price) not in (float, int)
        or not math.isfinite(corrected_price)
        or corrected_price <= 0
    ):
        raise ValueError(
            "correctedProductPrice must be a positive numeric value"
        )

    return {
        "listingId": _listing_id(data),
        "productPrice": corrected_price
    }


def _possible_correction_names(data: dict) -> list[str]:
    supplied = str(data.get("correctionMessageName") or "").strip()
    names = [supplied, *PRODUCT_CORRECTION_NAMES]

    return list(dict.fromkeys(name for name in names if name))


def _is_no_open_subscription(exc: Exception) -> bool:
    return (
        type(exc).__name__ == "NotFoundError"
        or getattr(exc, "status_code", None) == 404
    )


async def _correlate_corrected_product(
    client, data: dict, *, attempts: int = 24
) -> bool:

    payload = _correction_payload(data)

    if payload is None:
        print(
            "[S3 TC04] No correctedProductPrice supplied; waiting for producer",
            flush=True,
        )
        return False

    listing = payload["listingId"]
    names = _possible_correction_names(data)

    await asyncio.sleep(0.6)

    for attempt in range(attempts):

        for message_name in names:

            try:
                reply = await client.correlate_message(
                    data=MessageCorrelationRequest(
                        name=message_name,
                        correlation_key=listing,
                        variables=MessageCorrelationRequestVariables.from_dict(
                            payload
                        ),
                    )
                )

            except Exception as exc:

                if _is_no_open_subscription(exc):
                    continue

                print(
                    f"[S3 TC04] Correlation API error for {listing}: "
                    f"{type(exc).__name__}: {exc}",
                    flush=True,
                )

                raise

            print(
                f"[S3 TC04] CORRECTION CORRELATED: "
                f"listingId={listing}, "
                f"message={message_name!r}, "
                f"productPrice={payload['productPrice']}, "
                f"processInstanceKey="
                f"{getattr(reply, 'process_instance_key', '<not returned>')}",
                flush=True,
            )

            return True

        if attempt != attempts - 1:
            await asyncio.sleep(0.5)

    print(
        f"[S3 TC04] NO MATCHING CATCH EVENT for listingId={listing}. "
        f"Tried message names: {names}. "
        "Check the deployed BPMN message and correlation key (=listingId).",
        flush=True,
    )

    return False


def _log_correlation_outcome(task: asyncio.Task) -> None:

    _pending_correlations.discard(task)

    if task.cancelled():
        print("[S3 TC04] Correction task cancelled", flush=True)
        return

    error = task.exception()

    if error:
        print(
            f"[S3 TC04] Correction task failed: {error}",
            flush=True,
        )


async def validate_product(job: ConnectedJobContext) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    name = str(data.get("productName") or "").strip()
    description = str(data.get("productDescription") or "").strip()
    price = data.get("productPrice")
    stock = data.get("stockQuantity")
    organic = data.get("organicClaimed", False)

    certificate = str(
        data.get("organicCertificateNumber") or ""
    ).strip()

    valid = (
        bool(name)
        and bool(description)
        and type(price) in (int, float)
        and math.isfinite(price)
        and price > 0
        and type(stock) in (int, float)
        and math.isfinite(stock)
        and stock >= 0
        and float(stock).is_integer()
        and type(organic) is bool
        and (not organic or bool(certificate))
    )

    print(
        f"[S3] Product validation for {listing}: {valid} (price={price})",
        flush=True,
    )

    return {"productValid": valid}


async def request_product_correction(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    print(
        f"[S3] Product correction requested for: {listing}",
        flush=True,
    )

    if _correction_payload(data) is not None:

        task = asyncio.create_task(
            _correlate_corrected_product(job.client, data)
        )

        _pending_correlations.add(task)
        task.add_done_callback(_log_correlation_outcome)

        print(
            f"[S3 TC04] Scheduled automatic price correction for {listing} "
            f"using process variable correctedProductPrice="
            f"{data['correctedProductPrice']}",
            flush=True,
        )

    else:

        print(
            f"[S3 TC04] No automatic correction for {listing}; "
            "waiting for producer message",
            flush=True,
        )

    return {"correctionRequested": True}


async def request_organic_verification(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name=VERIFY_REQUEST_MESSAGE,
            correlation_key=listing,
            time_to_live=300000,
            variables=MessagePublicationRequestVariables.from_dict({
                "listingId": listing,
                "organicCertificateNumber": data.get(
                    "organicCertificateNumber", ""
                ),
                "productName": data.get("productName", ""),
                "simulateVerificationTimeout": (
                    data.get("simulateVerificationTimeout") is True
                ),
            }),
        )
    )

    print(
        f"[S3] Organic verification request sent for: {listing}",
        flush=True,
    )

    return {"organicVerificationPending": True}


async def check_organic_certification(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    certificate = str(
        data.get("organicCertificateNumber") or ""
    ).strip()

    # Sandbox certificate, not real verification.
    valid = certificate == "ORG-12345"

    print(
        f"[S3] Organic certificate valid for {listing}: {valid}",
        flush=True,
    )

    # Withhold the verification result to simulate a timeout.
    if data.get("simulateVerificationTimeout") is True:

        print(
            f"[S3 TC05] Simulating OCVS response outage for {listing}: "
            "NO verification-result message will be published",
            flush=True,
        )

        return {"verificationResponseSuppressed": True}

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name=VERIFY_RESULT_MESSAGE,
            correlation_key=listing,
            time_to_live=300000,
            variables=MessagePublicationRequestVariables.from_dict({
                "listingId": listing,
                "certificateValid": valid,
            }),
        )
    )

    print(
        f"[S3] Verification result sent for: {listing}",
        flush=True,
    )

    return {"certificateValid": valid}


async def request_certificate_correction(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    print(
        f"[S3] Certificate correction requested for: {listing}",
        flush=True,
    )

    if (
        SIMULATE_CERTIFICATE_CORRECTION
        and data.get("simulateCertificateCorrection") is not False
    ):

        corrected = str(
            data.get("correctedOrganicCertificateNumber")
            or "ORG-12345"
        ).strip()

        await job.client.publish_message(
            data=MessagePublicationRequest(
                name=CERTIFICATE_CORRECTION_MESSAGE,
                correlation_key=listing,
                time_to_live=300000,
                variables=MessagePublicationRequestVariables.from_dict({
                    "listingId": listing,
                    "organicCertificateNumber": corrected,
                }),
            )
        )

        print(
            f"[S3] TEST MOCK: corrected certificate sent for {listing}",
            flush=True,
        )

    return {"certificateCorrectionRequested": True}


async def finish_ocvs_verification(
    job: ConnectedJobContext
) -> dict:

    listing = job.variables.to_dict().get(
        "listingId", "Unknown"
    )

    print(
        f"[S3] OCVS process finished for: {listing}",
        flush=True,
    )

    return {}


async def handle_verification_timeout(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    print(
        f"[S3 TC05] Camunda verification timeout fired for {listing}; "
        "listing remains PENDING_VERIFICATION (not published)",
        flush=True,
    )

    return {
        "verificationTimedOut": True,
        "organicVerificationPending": True,
        "listingStatus": "PENDING_VERIFICATION",
    }


# Records a notification for the demo; no real email is sent.
async def notify_producer_verification_timeout(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    product = str(
        data.get("productName") or "your product"
    ).strip()

    producer_email = str(
        data.get("producerEmail") or ""
    ).strip()

    message = (
        f"Organic verification for product '{product}' "
        f"(listing {listing}) has timed out. "
        "The listing remains pending verification and is not published. "
        "Please try again later or contact marketplace support."
    )

    if producer_email:

        print(
            f"[S3 TC05] SIMULATED producer notification to {producer_email} "
            f"for listing {listing}: {message}",
            flush=True,
        )

        return {
            "producerNotificationStatus": "SIMULATED",
            "producerNotificationRecipient": producer_email,
            "producerNotificationMessage": message,
            "producerNotificationSimulated": True,
        }

    print(
        f"[S3 TC05] No producerEmail for listing {listing}; "
        "producer notification needs manual follow-up",
        flush=True,
    )

    return {
        "producerNotificationStatus": "MANUAL_FOLLOWUP_REQUIRED",
        "producerNotificationSimulated": False,
        "producerNotificationMessage": message,
    }


# Demo-only publication: no product database is updated.
async def publish_product(job: ConnectedJobContext) -> dict:

    data = job.variables.to_dict()
    listing = _listing_id(data)

    print(
        f"[S3] Product published: "
        f"{data.get('productName', 'Unknown')} ({listing})",
        flush=True,
    )

    return {"listingStatus": "PUBLISHED"}


# NEW: Producer-to-Marketplace interface integration.
async def send_product_listing(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()

    listing = str(
        data.get("listingId") or uuid.uuid4()
    )

    fields = (
        "productName",
        "productDescription",
        "productPrice",
        "stockQuantity",
        "organicClaimed",
        "organicCertificateNumber",
        "allergenStatus",
        "crossContaminationInfo",
        "unitOfMeasurement",
        "allergens",
        "producerEmail",
    )

    payload = {
        key: data[key]
        for key in fields
        if key in data
    }

    payload["listingId"] = listing

    payload.setdefault("organicClaimed", False)
    payload.setdefault("organicCertificateNumber", "")

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name="brfn-s3-product-listing-submitted",
            correlation_key=listing,
            time_to_live=60000,
            variables=MessagePublicationRequestVariables.from_dict(
                payload
            ),
        )
    )

    print(
        f"[S3] Producer listing submitted: {listing}",
        flush=True,
    )

    return {
        "listingId": listing,
        "productListingSubmitted": True,
    }


async def run_workers() -> None:

    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        worker_callbacks = {

            "send-product-listing":
                send_product_listing,

            "brfn-s3-validate-product":
                validate_product,

            "brfn-s3-request-product-correction":
                request_product_correction,

            "brfn-s3-send-organic-verification-request":
                request_organic_verification,

            "brfn-s3-check-organic-certification":
                check_organic_certification,

            "brfn-s3-request-certificate-correction":
                request_certificate_correction,

            "brfn-s3-publish-product":
                publish_product,

            "handle-certification-timeout":
                handle_verification_timeout,

            "brfn-s3-handle-certification-timeout":
                handle_verification_timeout,

            "brfn-s3-notify-producer-verification-timeout":
                notify_producer_verification_timeout,

            "brfn-s3-finish-organic-verification":
                finish_ocvs_verification,

            "send-organic-verification-result":
                finish_ocvs_verification,
        }

        for job_type, callback in worker_callbacks.items():

            client.create_job_worker(
                config=WorkerConfig(
                    job_type=job_type,
                    job_timeout_milliseconds=30000,
                ),
                callback=callback,
            )

        print("[S3] Workers ready)", flush=True)

        await client.run_workers()


async def resume_waiting_instance(
    variables_file: Path
) -> None:

    data = json.loads(
        variables_file.read_text(encoding="utf-8")
    )

    listing = _listing_id(data)

    if _correction_payload(data) is None:
        raise ValueError(
            "JSON must contain a valid correctedProductPrice "
            "(and not disable simulation)"
        )

    print(
        f"[S3 TC04] Resuming waiting correction for listingId={listing}",
        flush=True,
    )

    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        success = await _correlate_corrected_product(
            client, data, attempts=5
        )

    if not success:
        raise RuntimeError(
            "No active correction catch event matched. "
            "Check that listingId and the deployed "
            "message/correlation key are correct."
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="BRFN Sprint 3 workers for TC01–TC05"
    )

    parser.add_argument(
        "--resume-waiting",
        type=Path,
        metavar="VARIABLES_JSON",
        help=(
            "Send a correction to an existing waiting TC04 "
            "instance using JSON variables"
        ),
    )

    args = parser.parse_args()

    asyncio.run(
        resume_waiting_instance(args.resume_waiting)
        if args.resume_waiting
        else run_workers()
    )
