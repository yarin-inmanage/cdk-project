import re

from aws_cdk import Stack, aws_apigateway as apigw, aws_iam as iam, aws_lambda as _lambda
from constructs import Construct


def add_route(
    scope: Construct,
    parent: apigw.IResource,
    path_part: str,
    function: _lambda.IFunction,
    http_method: str = "ANY",
) -> apigw.Resource:
    """Creates an API route inside the caller's (nested) stack instead of the root stack.

    Each route costs 4 resources (Resource, method, OPTIONS, Lambda permission). Creating them
    in the service's nested stack keeps the root stack under CloudFormation's 500-resource limit.

    Uses a plain proxy Integration plus an explicit Lambda permission whose SourceArn has a
    wildcard stage. LambdaIntegration would put the stage name in the permission, which makes the
    nested stack reference the Stage and creates a circular dependency
    (Deployment -> nested stack -> Stage -> Deployment) that `cdk synth` does not report.

    Child routes (e.g. "{id}") must also be created with add_route, passing the parent route as
    `parent`, so every route gets its own Lambda permission. A child created with
    `resource.add_resource(...)` would have no permission and would return 500.

    Args:
        scope: The service's NestedStack (pass `self`).
        parent: The parent API Gateway resource, e.g. /api/website/1.0 or an earlier add_route result.
        path_part: The route segment, e.g. "book" or "{id}".
        function: The Lambda function that serves this route.
        http_method: HTTP method, "ANY" by default.

    Returns:
        The created resource, so child routes can be added with add_route().
    """
    # The parent path is part of the id so the same route name under different platforms/versions does not collide
    construct_id = f"Route{parent.path}/{path_part}".replace("/", "_")
    resource = apigw.Resource(scope, construct_id, parent=parent, path_part=path_part)

    # Same invoke URI that LambdaIntegration builds for a proxy integration
    stack = Stack.of(scope)
    invoke_uri = (
        f"arn:{stack.partition}:apigateway:{stack.region}"
        f":lambda:path/2015-03-31/functions/{function.function_arn}/invocations"
    )
    integration = apigw.Integration(
        type=apigw.IntegrationType.AWS_PROXY,
        integration_http_method="POST",
        uri=invoke_uri,
    )
    resource.add_method(http_method, integration)

    # API Gateway path variables ({id}) become "*" in the permission, same as LambdaIntegration did
    permission_path = re.sub(r"\{[^/]+\}", "*", resource.path)
    # "*" stage keeps the permission free of any Stage reference; "*" method covers ANY
    source_arn = resource.api.arn_for_execute_api(
        "*" if http_method == "ANY" else http_method, permission_path, "*"
    )
    function.add_permission(
        f"Perm{construct_id}",
        principal=iam.ServicePrincipal("apigateway.amazonaws.com"),
        action="lambda:InvokeFunction",
        source_arn=source_arn,
    )
    return resource
