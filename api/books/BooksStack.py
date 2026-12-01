from aws_cdk import NestedStack, aws_lambda as _lambda
from constructs import Construct

from infrastructure.ApiRoute import add_route
from infrastructure.ApiStack import ApiGatewayConstruct
from infrastructure.Platform import Platform

SUPPORTED_PLATFORMS = {
    Platform.WEBSITE: ["1.0"],
}


class BooksStack(NestedStack):
    """Provisions the Books Lambda and its API Gateway route."""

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

        book_lambda = create_lambda_function(
            scope=self,
            id="BookFunction",
            function_name=f"books-{stage}",
            handler="lambdas.Books.handler",
            code_path="api/books",
            shared_layer=shared_layer,
            stage=stage,
        )

        # API Gateway routes -- one per supported platform+version
        routes = {
            "book": ("ANY", book_lambda),
        }

        for platform, versions in SUPPORTED_PLATFORMS.items():
            for version in versions:
                resource = api_construct.get_platform_version_resource(platform, version)
                for route_name, (http_method, route_function) in routes.items():
                    book_resource = add_route(self, resource, route_name, route_function, http_method=http_method)
                    # GET /book/{id} -- a child route needs its own add_route call to get a Lambda permission
                    add_route(self, book_resource, "{id}", route_function, http_method=http_method)
