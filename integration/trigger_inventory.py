import asyncio
import uuid

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
)


async def main():
    inventory_id = str(uuid.uuid4())

    variables = {
        "productName": "Carrots",
        "stockQuantity": -10,
        "availabilityStartDate": "2026-12-01",
        "availabilityEndDate": "2026-12-31",
        "inventoryUpdateId": inventory_id
    }

    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        await client.publish_message(
            data=MessagePublicationRequest(
                name="InventoryUpdateReceived",
                correlation_key=inventory_id,
                time_to_live=60000,
                variables=MessagePublicationRequestVariables.from_dict(
                    variables
                )
            )
        )

        print("Invalid inventory update published!")
        print(f"Inventory update ID: {inventory_id}")


if __name__ == "__main__":
    asyncio.run(main())