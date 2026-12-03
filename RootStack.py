# RootStack.py
import aws_cdk as cdk
from aws_cdk import Stack, BundlingOptions, aws_lambda as _lambda
from constructs import Construct

from api.books.BooksStack import BooksStack
from api.instruments.InstrumentsStack import InstrumentsStack
from api.instrument_brands.InstrumentBrandsStack import InstrumentBrandsStack
from api.instrument_categories.InstrumentCategoriesStack import InstrumentCategoriesStack

from infrastructure.ApiStack import ApiGatewayConstruct
from infrastructure.SharedLayerBundling import LocalLayerBundler, compute_layer_hash

class RootStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, stage: str = "dev", **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Shared Lambda Layer: the shared package plus its pip dependencies (e.g. the MySQL driver)
        shared_layer = _lambda.LayerVersion(
            self, "BookStoreSharedLayer",
            code=_lambda.Code.from_asset(
                ".",
                # Hash only the layer's real inputs instead of walking the whole repo
                asset_hash_type=cdk.AssetHashType.CUSTOM,
                asset_hash=compute_layer_hash(),
                bundling=BundlingOptions(
                    # Built with the host's pip first; Docker is only the fallback
                    local=LocalLayerBundler(),
                    image=_lambda.Runtime.PYTHON_3_11.bundling_image,
                    user="root",
                    command=[
                        "bash", "-c",
                        "pip install -r shared/python/requirements.txt -t /asset-output/python "
                        "&& cp -r shared/python/shared /asset-output/python/shared"
                    ],
                ),
            ),
            compatible_runtimes=[_lambda.Runtime.PYTHON_3_11]
        )

        # API Gateway -- services register their routes on it via api_construct
        self.api_construct = ApiGatewayConstruct(
            self,
            "ApiGateway",
            stage=stage,
        )

        BooksStack(
            self,
            "MyBooksStack",
            api_construct=self.api_construct,
            shared_layer=shared_layer,
            stage=stage
        )

        InstrumentsStack(
            self,
            "MyInstrumentsStack",
            api_construct=self.api_construct,
            shared_layer=shared_layer,
            stage=stage
        )

        InstrumentBrandsStack(
            self,
            "MyInstrumentBrandsStack",
            api_construct=self.api_construct,
            shared_layer=shared_layer,
            stage=stage
        )

        InstrumentCategoriesStack(
            self,
            "MyInstrumentCategoriesStack",
            api_construct=self.api_construct,
            shared_layer=shared_layer,
            stage=stage
        )
