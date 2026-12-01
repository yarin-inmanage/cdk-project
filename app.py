#!/usr/bin/env python3
import aws_cdk as cdk
from dotenv import load_dotenv
load_dotenv()

from RootStack import RootStack

app = cdk.App()
env = app.node.try_get_context("env") or "dev"

RootStack(
    app,
    "Welcome",
    stage="dev"
)
app.synth()