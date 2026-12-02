from aws_cdk import NestedStack, aws_lambda as _lambda
from constructs import Construct

from infrastructure.ApiRoute import add_route
from infrastructure.ApiStack import ApiGatewayConstruct
from infrastructure.Platform import Platform

SUPPORTED_PLATFORMS = {
    Platform.WEBSITE: ["1.0"],
}


class InstrumentsStack(NestedStack):
    """Provisions the Instruments Lambda and its API Gateway route."""

    def __init__(
            self,
            scope: Construct,
            construct_id: str,
            api_construct: ApiGatewayConstruct,
            shared_layer: _lambda.ILayerVersion,
            stage: str,
            **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)
        from infrastructure.BaseLambdaConstruct import create_lambda_function

        instrument_lambda = create_lambda_function(
            scope=self,
            id="InstrumentFunction",
            function_name=f"instruments-{stage}",
            handler="lambdas.Instruments.handler",
            code_path="api/instruments",
            shared_layer=shared_layer,
            stage=stage,
        )

        # API Gateway routes -- one per supported platform+version
        routes = {
            "instrument": ("ANY", instrument_lambda),
        }

        for platform, versions in SUPPORTED_PLATFORMS.items():
            for version in versions:
                resource = api_construct.get_platform_version_resource(platform, version)
                for route_name, (http_method, route_function) in routes.items():
                    instrument_resource = add_route(self, resource, route_name, route_function, http_method=http_method)
                    # Collection GET filters use query parameters; this child route handles item operations.
                    add_route(
                        self,
                        instrument_resource,
                        "{id}",
                        route_function,
                    )
