
import asyncio

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
)


async def main():

    listing_id = "ae283de6-ac59-4a2d-b65b-259e79390351"

    variables = {
        "listingId": listing_id,
        "organicCertificateNumber": "ORG-12345"
    }

    async with CamundaAsyncClient(
        configuration={"CAMUNDA_LOAD_ENVFILE": "true"}
    ) as client:

        await client.publish_message(
            data=MessagePublicationRequest(
                name="brfn-s3-corrected-certificate-details",
                correlation_key=listing_id,
                time_to_live=60000,
                variables=MessagePublicationRequestVariables.from_dict(
                    variables
                )
            )
        )

        print("Corrected organic certificate submitted!")
        print(f"Listing ID: {listing_id}")
        print("Corrected certificate: ORG-12345")


if __name__ == "__main__":
    asyncio.run(main())
