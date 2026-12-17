#!/bin/bash
# Compresses the Synthea CSVs and uploads each table to its own raw/<table>/ prefix.
# The bucket name is read from the AcrStorage stack outputs, never hardcoded.
set -euo pipefail

SRC="${SRC:-data/synthea/csv}"
STACK="${STACK:-AcrStorage}"
TABLES="patients encounters conditions medications observations"

BUCKET=$(aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='DataBucketName'].OutputValue" --output text)
echo "Target: s3://$BUCKET/raw/"

for t in $TABLES; do
  if [ ! -f "$SRC/$t.csv.gz" ] || [ "$SRC/$t.csv" -nt "$SRC/$t.csv.gz" ]; then
    echo "Compressing $t.csv ..."
    gzip -kf "$SRC/$t.csv"
  fi
  echo "Uploading $t ..."
  aws s3 cp "$SRC/$t.csv.gz" "s3://$BUCKET/raw/$t/$t.csv.gz" --only-show-errors
done

aws s3 ls "s3://$BUCKET/raw/" --recursive --human-readable --summarize
