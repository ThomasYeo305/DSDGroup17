from datetime import date
import asyncio
import math

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    ConnectedJobContext,
    WorkerConfig,
)


def check_product_availability(
    stock_quantity,
    season_start,
    season_end,
    today=None
):
    if today is None:
        today = date.today()

    # Validate stock quantity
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

    # Validate seasonal dates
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

    # Check availability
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
    return {"productStatus": "AVAILABLE"}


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

async def send_inventory_update_confirmation(
    job: ConnectedJobContext
) -> dict:
    data = job.variables.to_dict()
    product_name = data.get("productName", "Unknown Product")

    print(
        f"Inventory update confirmation sent for {product_name}"
    )

    return {"inventoryConfirmationSent": True}


async def main():
    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        client.create_job_worker(
            config=WorkerConfig(
                job_type="check-seasonal-availability",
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

        # Producer inventory update
        client.create_job_worker(
            config=WorkerConfig(
                job_type="update-inventory",
                job_timeout_milliseconds=30000,
            ),
            callback=update_product_catalogue_and_inventory,
        )

        # Scheduled seasonal availability update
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

        await client.run_workers()

if __name__ == "__main__":
    asyncio.run(main())
