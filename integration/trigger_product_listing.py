
import asyncio
import uuid

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
)


async def main():

    listing_id = str(uuid.uuid4())

    variables = {
        "listingId": listing_id,
        "productName": "Organic Cucumbers",
        "productDescription": "Locally grown organic cucumbers",
        "productPrice": 3.00,
        "stockQuantity": 75,
        "organicClaimed": True,
        "organicCertificateNumber": "ORG-12345",
        "simulateVerificationTimeout": True,
        "producerEmail": "producer@example.com"
    }

    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        await client.publish_message(
            data=MessagePublicationRequest(
                name="brfn-s3-product-listing-submitted",
                correlation_key=listing_id,
                time_to_live=60000,
                variables=MessagePublicationRequestVariables.from_dict(
                    variables
                )
            )
        )

        print("Verification timeout test submitted!")
        print(f"Listing ID: {listing_id}")
        print("Product: Organic Cucumbers")
        print("Simulated verification timeout: True")


if __name__ == "__main__":
    asyncio.run(main())
