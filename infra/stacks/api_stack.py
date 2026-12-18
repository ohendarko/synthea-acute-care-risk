"""API layer: the model container on Lambda behind a throttled HTTP API, with alarms."""

from pathlib import Path

from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_apigatewayv2 as apigw
from aws_cdk import aws_apigatewayv2_integrations as integrations
from aws_cdk import aws_cloudwatch as cloudwatch
from aws_cdk import aws_cloudwatch_actions as cw_actions
from aws_cdk import aws_ecr_assets as ecr_assets
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subs
from constructs import Construct

REPO_ROOT = Path(__file__).resolve().parents[2]

# Public, unauthenticated API (ADR-0008): throttling is the abuse and cost guard.
RATE_LIMIT_PER_SECOND = 2
BURST_LIMIT = 5


class ApiStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        log_group = logs.LogGroup(
            self,
            "ApiLogs",
            retention=logs.RetentionDays.TWO_WEEKS,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Least privilege: the function may write to its own log group and nothing else.
        role = iam.Role(
            self,
            "ApiRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="acr API Lambda: write to its own log group only",
        )
        log_group.grant_write(role)

        fn = lambda_.DockerImageFunction(
            self,
            "ApiFunction",
            code=lambda_.DockerImageCode.from_image_asset(
                str(REPO_ROOT),
                platform=ecr_assets.Platform.LINUX_AMD64,
            ),
            architecture=lambda_.Architecture.X86_64,
            memory_size=1024,
            timeout=Duration.seconds(30),
            role=role,
            log_group=log_group,
            description="Acute-care risk model API (synthetic data, not for clinical use)",
        )

        api = apigw.HttpApi(
            self,
            "HttpApi",
            description="Acute-care risk model API",
            default_integration=integrations.HttpLambdaIntegration("LambdaIntegration", fn),
        )
        stage = api.default_stage.node.default_child
        stage.default_route_settings = apigw.CfnStage.RouteSettingsProperty(
            throttling_rate_limit=RATE_LIMIT_PER_SECOND,
            throttling_burst_limit=BURST_LIMIT,
        )

        topic = sns.Topic(self, "AlarmTopic", display_name="acr API alarms")
        email = self.node.try_get_context("alarm_email")
        if email:
            topic.add_subscription(subs.EmailSubscription(email))

        alarms = {
            "LambdaErrors": fn.metric_errors(period=Duration.minutes(5), statistic="Sum"),
            "Api5xx": api.metric_server_error(period=Duration.minutes(5), statistic="Sum"),
        }
        for name, metric in alarms.items():
            alarm = cloudwatch.Alarm(
                self,
                f"{name}Alarm",
                metric=metric,
                threshold=1,
                evaluation_periods=1,
                comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
                treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
            )
            alarm.add_alarm_action(cw_actions.SnsAction(topic))
            CfnOutput(self, f"{name}AlarmName", value=alarm.alarm_name)

        CfnOutput(self, "ApiUrl", value=api.api_endpoint)
        CfnOutput(self, "LogGroupName", value=log_group.log_group_name)
