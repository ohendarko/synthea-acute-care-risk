#!/usr/bin/env python3
"""CDK entry point: one app, one stack per concern."""

import os

import aws_cdk as cdk
from stacks.api_stack import ApiStack
from stacks.ci_stack import CiStack
from stacks.storage_stack import StorageStack

app = cdk.App()
env = cdk.Environment(
    account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
    region=os.environ.get("CDK_DEFAULT_REGION", "us-east-2"),
)

StorageStack(app, "AcrStorage", env=env)
ApiStack(app, "AcrApi", env=env)
CiStack(app, "AcrCi", env=env)
cdk.Tags.of(app).add("project", "synthea-acute-care-risk")

app.synth()
