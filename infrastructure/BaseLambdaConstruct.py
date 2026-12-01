# infrastructure/BaseLambdaConstruct.py
from aws_cdk import aws_lambda as _lambda
from constructs import Construct


def create_lambda_function(
        scope: Construct,
        id: str,
        function_name: str,

        handler: str,
        code_path: str,
        shared_layer: _lambda.ILayerVersion,
        stage: str,
        **kwargs
) -> _lambda.Function:
    """Creates a Lambda function pre-configured with project-wide defaults."""

    return _lambda.Function(
        scope, id,
        function_name=function_name,
        runtime=_lambda.Runtime.PYTHON_3_11,
        handler=handler,
        code=_lambda.Code.from_asset(code_path),
        layers=[shared_layer],
        environment={
            "STAGE": stage,
            "PROJECT_NAME": "Bookstore"
        },
        **kwargs
    )