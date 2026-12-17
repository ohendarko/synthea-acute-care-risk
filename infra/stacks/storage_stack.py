"""Storage and query layer: S3 data lake, Glue catalog, Athena workgroup."""

from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_athena as athena
from aws_cdk import aws_glue as glue
from aws_cdk import aws_s3 as s3
from constructs import Construct

# Hard cap on data scanned by any single Athena query in this workgroup.
BYTES_SCANNED_CUTOFF = 10 * 1024**3  # 10 GB


class StorageStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Settings every bucket shares. DESTROY + auto-delete is deliberate:
        # all data here can be regenerated from scripts/, so teardown must be clean.
        common = {
            "block_public_access": s3.BlockPublicAccess.BLOCK_ALL,
            "encryption": s3.BucketEncryption.S3_MANAGED,
            "enforce_ssl": True,
            "removal_policy": RemovalPolicy.DESTROY,
            "auto_delete_objects": True,
        }

        self.data_bucket = s3.Bucket(
            self,
            "DataBucket",
            versioned=True,
            lifecycle_rules=[
                s3.LifecycleRule(noncurrent_version_expiration=Duration.days(7)),
            ],
            **common,
        )

        self.results_bucket = s3.Bucket(
            self,
            "AthenaResultsBucket",
            lifecycle_rules=[s3.LifecycleRule(expiration=Duration.days(7))],
            **common,
        )

        self.database = glue.CfnDatabase(
            self,
            "GlueDatabase",
            catalog_id=self.account,
            database_input=glue.CfnDatabase.DatabaseInputProperty(
                name="acr",
                description="Synthea acute-care risk pipeline",
            ),
        )

        self.workgroup = athena.CfnWorkGroup(
            self,
            "AthenaWorkGroup",
            name="acr",
            state="ENABLED",
            recursive_delete_option=True,
            work_group_configuration=athena.CfnWorkGroup.WorkGroupConfigurationProperty(
                enforce_work_group_configuration=False,
                publish_cloud_watch_metrics_enabled=True,
                bytes_scanned_cutoff_per_query=BYTES_SCANNED_CUTOFF,
                engine_version=athena.CfnWorkGroup.EngineVersionProperty(
                    selected_engine_version="Athena engine version 3",
                ),
                result_configuration=athena.CfnWorkGroup.ResultConfigurationProperty(
                    output_location=f"s3://{self.results_bucket.bucket_name}/results/",
                    encryption_configuration=athena.CfnWorkGroup.EncryptionConfigurationProperty(
                        encryption_option="SSE_S3",
                    ),
                ),
            ),
        )

        CfnOutput(self, "DataBucketName", value=self.data_bucket.bucket_name)
        CfnOutput(self, "ResultsBucketName", value=self.results_bucket.bucket_name)
        CfnOutput(self, "WorkGroupName", value=self.workgroup.name)
