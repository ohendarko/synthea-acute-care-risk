"""Upload the trained model and its metrics to s3://<data-bucket>/models/<data_hash>/.

The deploy workflow downloads the model whose data_hash is in the committed
reports/metrics.json, so the deployed model is always the one whose metrics are in the repo.
Usage: python scripts/publish_model.py
"""

import json
from pathlib import Path

import boto3

from acr.athena import stack_output


def main() -> None:
    metrics = json.loads(Path("reports/metrics.json").read_text(encoding="utf-8"))
    prefix = f"models/{metrics['data']['data_hash']}/"
    bucket = stack_output("DataBucketName")
    s3 = boto3.client("s3")
    for path in (Path("artifacts/model.joblib"), Path("reports/metrics.json")):
        s3.upload_file(str(path), bucket, prefix + path.name)
        print(f"uploaded s3://{bucket}/{prefix}{path.name}")


if __name__ == "__main__":
    main()
