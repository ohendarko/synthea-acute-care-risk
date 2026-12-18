"""GitHub Actions deploy identity via OIDC: no AWS keys are stored in GitHub (ADR-0009)."""

from aws_cdk import CfnOutput, Duration, Stack
from aws_cdk import aws_iam as iam
from constructs import Construct

# GitHub puts immutable numeric IDs in the OIDC subject (owner@id/repo@id). Pinning them
# also means a deleted-and-recreated repo with the same name cannot assume this role.
GITHUB_REPO = "ohendarko@136020954/synthea-acute-care-risk@1500020059"
GITHUB_BRANCH = "main"
OIDC_HOST = "token.actions.githubusercontent.com"


class CiStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        provider = iam.OpenIdConnectProvider(
            self,
            "GitHubOidc",
            url=f"https://{OIDC_HOST}",
            client_ids=["sts.amazonaws.com"],
        )

        # Only workflows running on main in this one repository can assume the role.
        role = iam.Role(
            self,
            "GitHubDeployRole",
            description="Assumed by GitHub Actions on main to deploy the API",
            max_session_duration=Duration.hours(1),
            assumed_by=iam.WebIdentityPrincipal(
                provider.open_id_connect_provider_arn,
                conditions={
                    "StringEquals": {
                        f"{OIDC_HOST}:aud": "sts.amazonaws.com",
                        f"{OIDC_HOST}:sub": f"repo:{GITHUB_REPO}:ref:refs/heads/{GITHUB_BRANCH}",
                    }
                },
            ),
        )

        # Deploy by assuming the CDK bootstrap roles, exactly as `cdk deploy` does locally.
        role.add_to_policy(
            iam.PolicyStatement(
                sid="AssumeCdkBootstrapRoles",
                actions=["sts:AssumeRole"],
                resources=[f"arn:aws:iam::{self.account}:role/cdk-*"],
            )
        )
        role.add_to_policy(
            iam.PolicyStatement(
                sid="ReadStackOutputs",
                actions=["cloudformation:DescribeStacks"],
                resources=[f"arn:aws:cloudformation:{self.region}:{self.account}:stack/Acr*/*"],
            )
        )
        role.add_to_policy(
            iam.PolicyStatement(
                sid="ReadPublishedModels",
                actions=["s3:GetObject"],
                resources=["arn:aws:s3:::acrstorage-databucket*/models/*"],
            )
        )

        CfnOutput(self, "DeployRoleArn", value=role.role_arn)
