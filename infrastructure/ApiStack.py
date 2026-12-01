from aws_cdk import aws_apigateway as apigw
from constructs import Construct

from infrastructure.Platform import Platform


class ApiGatewayConstruct(Construct):
    """Shared API Gateway construct used by all services.

    Creates one REST API. Individual service stacks register their routes under
    /api/{platform}/{version} through get_platform_version_resource().
    """

    def __init__(self, scope: Construct, construct_id: str, stage: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        # Central REST API -- every service stack adds routes to this instance
        self.api = apigw.RestApi(
            self,
            "BookstoreApi",
            rest_api_name=f"Bookstore-API-{stage}",
            description=f"Bookstore shared API Gateway -- {stage}",
            deploy_options=apigw.StageOptions(
                stage_name=stage,
            ),
            # OPTIONS requests are answered by API Gateway itself and never reach a Lambda
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=[
                    "Content-Type",
                    "Authorization",
                    "X-Amz-Date",
                    "X-Api-Key",
                ],
            ),
        )

        # /api -- top-level prefix shared by all platform routes
        self._api_resource = self.api.root.add_resource("api")

        # CDK throws if add_resource() is called twice with the same path segment on the
        # same parent. Several services can share a platform or a platform+version, so each
        # segment is cached after it is created and reused on later calls.
        self._platform_resources: dict[Platform, apigw.Resource] = {}
        self._platform_version_resources: dict[str, apigw.Resource] = {}

    def get_platform_version_resource(self, platform: Platform, version: str) -> apigw.IResource:
        """Returns the resource node for /api/{platform}/{version}, creating it if needed.

        Args:
            platform: Platform enum member (e.g. Platform.WEBSITE).
            version: API version string (e.g. "1.0").

        Returns:
            The API Gateway resource at /api/{platform}/{version}.
        """
        cache_key = f"{platform.value}/{version}"

        if cache_key in self._platform_version_resources:
            return self._platform_version_resources[cache_key]

        # Get or create the platform segment (/api/{platform})
        if platform not in self._platform_resources:
            self._platform_resources[platform] = self._api_resource.add_resource(platform.value)

        # Create the version segment (/api/{platform}/{version})
        version_resource = self._platform_resources[platform].add_resource(version)
        self._platform_version_resources[cache_key] = version_resource

        return version_resource
