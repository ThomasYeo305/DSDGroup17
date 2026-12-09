
import asyncio

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
)


async def main():

    inventory_id = "552e7f28-2890-4e73-83f0-9274414728a9"

    variables = {
        "inventoryUpdateId": inventory_id,
        "productName": "Carrots",
        "stockQuantity": 50,
        "availabilityStartDate": "2026-12-01",
        "availabilityEndDate": "2026-12-31"
    }

    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        await client.publish_message(
            data=MessagePublicationRequest(
                name="CorrectedInventoryInformationReceived",
                correlation_key=inventory_id,
                time_to_live=60000,
                variables=MessagePublicationRequestVariables.from_dict(
                    variables
                )
            )
        )

        print("Corrected inventory information published!")
        print(f"Inventory update ID: {inventory_id}")
        print("Product: Carrots")
        print("Corrected stock quantity: 50")


if __name__ == "__main__":
    asyncio.run(main())
