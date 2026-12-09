
from datetime import date
import asyncio
import math
import uuid

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    ConnectedJobContext,
    WorkerConfig,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
)


def check_product_availability(
    stock_quantity,
    season_start,
    season_end,
    today=None
):
    if today is None:
        today = date.today()

    if (
        isinstance(stock_quantity, bool)
        or not isinstance(stock_quantity, (int, float))
        or not math.isfinite(stock_quantity)
        or stock_quantity < 0
        or not float(stock_quantity).is_integer()
    ):
        raise ValueError(
            "Stock quantity must be a non-negative whole number"
        )

    if not season_start or not season_end:
        raise ValueError(
            "Season start and end dates are required"
        )

    try:
        if isinstance(season_start, str):
            season_start = date.fromisoformat(season_start)

        if isinstance(season_end, str):
            season_end = date.fromisoformat(season_end)

    except (ValueError, TypeError):
        raise ValueError("Invalid seasonal date format")

    if not isinstance(season_start, date) or not isinstance(season_end, date):
        raise ValueError("Invalid seasonal dates")

    if season_start > season_end:
        raise ValueError("Season start date cannot be after end date")

    if stock_quantity == 0:
        return {
            "productAvailable": False,
            "availabilityReason": "Out of stock"
        }

    if today < season_start:
        return {
            "productAvailable": False,
            "availabilityReason": "Season has not started"
        }

    if today > season_end:
        return {
            "productAvailable": False,
            "availabilityReason": "Season has ended"
        }

    return {
        "productAvailable": True,
        "availabilityReason": "In season and in stock"
    }


def validate_inventory_information(data):
    errors = []

    product_name = data.get("productName")

    if not isinstance(product_name, str) or not product_name.strip():
        errors.append("Product name is required")

    stock_quantity = data.get("stockQuantity")

    if (
        isinstance(stock_quantity, bool)
        or not isinstance(stock_quantity, (int, float))
        or not math.isfinite(stock_quantity)
        or stock_quantity < 0
        or not float(stock_quantity).is_integer()
    ):
        errors.append(
            "Stock quantity must be a non-negative whole number"
        )

    start_date = data.get("availabilityStartDate")
    end_date = data.get("availabilityEndDate")

    try:
        if not isinstance(start_date, str) or not start_date:
            raise ValueError()

        if not isinstance(end_date, str) or not end_date:
            raise ValueError()

        start_date = date.fromisoformat(start_date)
        end_date = date.fromisoformat(end_date)

        if start_date > end_date:
            errors.append(
                "Availability start date cannot be after end date"
            )

    except (ValueError, TypeError):
        errors.append(
            "Valid availability start and end dates are required"
        )

    return {
        "inventoryValid": len(errors) == 0,
        "validationError": "; ".join(errors)
    }


async def validate_inventory(job: ConnectedJobContext) -> dict:
    data = job.variables.to_dict()
    result = validate_inventory_information(data)

    inventory_update_id = data.get("inventoryUpdateId")

    if not inventory_update_id:
        inventory_update_id = str(uuid.uuid4())

    result["inventoryUpdateId"] = inventory_update_id

    print(f"Inventory validation: {result['inventoryValid']}")
    print(f"Inventory update ID: {inventory_update_id}")

    if result["validationError"]:
        print(f"Validation errors: {result['validationError']}")

    return result


# Producer-to-Marketplace integration
async def submit_inventory_details(job: ConnectedJobContext) -> dict:
    data = job.variables.to_dict()

    inventory_id = data.get("inventoryUpdateId") or str(uuid.uuid4())

    message_variables = {
        "inventoryUpdateId": inventory_id,
        "productName": data.get("productName"),
        "stockQuantity": data.get("stockQuantity"),
        "availabilityStartDate": data.get("availabilityStartDate"),
        "availabilityEndDate": data.get("availabilityEndDate")
    }

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name="InventoryUpdateReceived",
            correlation_key=str(inventory_id),
            time_to_live=60000,
            variables=MessagePublicationRequestVariables.from_dict(
                message_variables
            )
        )
    )

    print("Producer inventory details submitted successfully")
    print(f"Inventory update ID: {inventory_id}")
    print(f"Product: {data.get('productName')}")
    print(f"Stock quantity: {data.get('stockQuantity')}")

    return {
        "inventoryUpdateId": inventory_id,
        "inventorySubmitted": True
    }


async def send_inventory_correction_request(
    job: ConnectedJobContext
) -> dict:

    data = job.variables.to_dict()

    inventory_update_id = data.get("inventoryUpdateId")

    if inventory_update_id is None or str(inventory_update_id).strip() == "":
        raise ValueError(
            "Missing inventoryUpdateId. Cannot correlate correction request."
        )

    product_name = data.get("productName", "Unknown Product")
    validation_error = data.get(
        "validationError",
        "Please review and correct the inventory information."
    )

    message_variables = {
        "inventoryUpdateId": str(inventory_update_id),
        "productName": product_name,
        "validationError": validation_error
    }

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name="CorrectionRequest",
            correlation_key=str(inventory_update_id),
            time_to_live=60000,
            variables=MessagePublicationRequestVariables.from_dict(
                message_variables
            ),
        )
    )

    print(f"Correction request published for {product_name}")
    print(f"Inventory update ID: {inventory_update_id}")
    print(f"Reason: {validation_error}")

    return {
        "correctionRequestPublished": True
    }


# UPDATED: Unique inventory ID correlation
async def resubmit_inventory_update(job: ConnectedJobContext) -> dict:
    data = job.variables.to_dict()

    inventory_id = data.get("inventoryUpdateId")

    if not inventory_id:
        raise ValueError("Missing inventoryUpdateId")

    message_variables = {
        "inventoryUpdateId": inventory_id,
        "productName": data.get("productName"),
        "stockQuantity": data.get("stockQuantity"),
        "availabilityStartDate": data.get("availabilityStartDate"),
        "availabilityEndDate": data.get("availabilityEndDate")
    }

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name="CorrectedInventoryInformationReceived",
            correlation_key=str(inventory_id),
            time_to_live=60000,
            variables=MessagePublicationRequestVariables.from_dict(
                message_variables
            )
        )
    )

    print("Corrected inventory information published!")
    print(f"Inventory update ID: {inventory_id}")

    return {"correctedInventorySubmitted": True}


# Retrieve products for seasonal availability
async def retrieve_products(job: ConnectedJobContext) -> dict:
    data = job.variables.to_dict()

    product = {
        "productName": data.get(
            "productName", "Strawberries"
        ),
        "stockQuantity": data.get(
            "stockQuantity", 50
        ),
        "availabilityStartDate": data.get(
            "availabilityStartDate", "2026-06-01"
        ),
        "availabilityEndDate": data.get(
            "availabilityEndDate", "2026-09-30"
        )
    }

    print("Retrieved product with seasonal availability")
    print(f"Product: {product['productName']}")
    print(f"Stock quantity: {product['stockQuantity']}")

    return product


async def check_seasonal_availability(job: ConnectedJobContext) -> dict:
    data = job.variables.to_dict()

    result = check_product_availability(
        stock_quantity=data.get("stockQuantity"),
        season_start=data.get("availabilityStartDate"),
        season_end=data.get("availabilityEndDate")
    )

    print(
        f"Seasonal availability: "
        f"{result['productAvailable']} - "
        f"{result['availabilityReason']}"
    )

    return result


async def set_product_available(job: ConnectedJobContext) -> dict:
    data = job.variables.to_dict()
    product_name = data.get("productName", "Unknown Product")

    print(f"{product_name} marked as AVAILABLE")

    return {
        "productStatus": "AVAILABLE",
        "validatedStockQuantity": data.get("stockQuantity")
    }


async def set_product_unavailable(job: ConnectedJobContext) -> dict:
    data = job.variables.to_dict()
    product_name = data.get("productName", "Unknown Product")
    reason = data.get("availabilityReason", "Not available")

    print(f"{product_name} marked as UNAVAILABLE: {reason}")

    return {"productStatus": "UNAVAILABLE"}


async def update_product_catalogue_and_inventory(
    job: ConnectedJobContext
) -> dict:
    data = job.variables.to_dict()

    product_name = data.get("productName", "Unknown Product")
    stock_quantity = data.get("stockQuantity", 0)
    product_status = data.get("productStatus", "UNKNOWN")

    print(f"Updating catalogue and inventory for: {product_name}")
    print(f"Stock quantity: {stock_quantity}")
    print(f"Product status: {product_status}")

    return {
        "catalogueUpdated": True,
        "inventoryUpdated": True
    }


# Marketplace-to-Producer confirmation integration
async def send_inventory_update_confirmation(
    job: ConnectedJobContext
) -> dict:
    data = job.variables.to_dict()

    inventory_id = data.get("inventoryUpdateId")
    product_name = data.get("productName", "Unknown Product")

    if not inventory_id:
        raise ValueError("Missing inventoryUpdateId")

    message_variables = {
        "inventoryUpdateId": inventory_id,
        "productName": product_name,
        "stockQuantity": data.get("stockQuantity"),
        "productStatus": data.get("productStatus"),
        "inventoryConfirmationSent": True
    }

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name="UpdateConfirmation",
            correlation_key=str(inventory_id),
            time_to_live=60000,
            variables=MessagePublicationRequestVariables.from_dict(
                message_variables
            )
        )
    )

    print(f"Inventory update confirmation sent for {product_name}")
    print(f"Confirmation ID: {inventory_id}")

    return {"inventoryConfirmationSent": True}


async def main():
    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        client.create_job_worker(
            config=WorkerConfig(
                job_type="submits inventory details",
                job_timeout_milliseconds=30000,
            ),
            callback=submit_inventory_details,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="check-availability",
                job_timeout_milliseconds=30000,
            ),
            callback=check_seasonal_availability,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="set-product-available",
                job_timeout_milliseconds=30000,
            ),
            callback=set_product_available,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="set-product-unavailable",
                job_timeout_milliseconds=30000,
            ),
            callback=set_product_unavailable,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="update-inventory",
                job_timeout_milliseconds=30000,
            ),
            callback=update_product_catalogue_and_inventory,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="update-product-catalogue-and-inventory",
                job_timeout_milliseconds=30000,
            ),
            callback=update_product_catalogue_and_inventory,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="send-inventory-update-confirmation",
                job_timeout_milliseconds=30000,
            ),
            callback=send_inventory_update_confirmation,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="resubmit-inventory-update",
                job_timeout_milliseconds=30000,
            ),
            callback=resubmit_inventory_update,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="validate-inventory",
                job_timeout_milliseconds=30000,
            ),
            callback=validate_inventory,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="send-inventory-correction-request",
                job_timeout_milliseconds=30000,
            ),
            callback=send_inventory_correction_request,
        )

        client.create_job_worker(
            config=WorkerConfig(
                job_type="retrieve-products",
                job_timeout_milliseconds=30000,
            ),
            callback=retrieve_products,
        )

        print("Inventory integration workers are running!")

        await client.run_workers()


if __name__ == "__main__":
    asyncio.run(main())
