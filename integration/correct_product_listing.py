
import asyncio

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
)


async def main():

    listing_id = "2e63b7ae-b8a5-4e10-bae4-e18cf3342c89"

    variables = {
        "listingId": listing_id,
        "productName": "Fresh Potatoes",
        "productDescription": "Locally grown fresh potatoes",
        "productPrice": 5.00,
        "stockQuantity": 100,
        "organicClaimed": False,
        "organicCertificateNumber": ""
    }

    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        await client.publish_message(
            data=MessagePublicationRequest(
                name="brfn-s3-corrected-product-details",
                correlation_key=listing_id,
                time_to_live=60000,
                variables=MessagePublicationRequestVariables.from_dict(
                    variables
                )
            )
        )

        print("Corrected product information published!")
        print(f"Listing ID: {listing_id}")
        print("Product: Fresh Potatoes")
        print("Corrected price: 5.00")


if __name__ == "__main__":
    asyncio.run(main())
