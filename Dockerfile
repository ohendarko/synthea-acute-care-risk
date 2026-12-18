# AWS Lambda Python 3.12 base image: same Python as training (ADR-0002).
FROM public.ecr.aws/lambda/python:3.12

# Install the package with only its api extras, pinned to the exact versions used in
# training (the lock file as a constraint), so the pickled model loads identically.
COPY pyproject.toml requirements-dev.lock README.md /tmp/build/
COPY src /tmp/build/src
RUN pip install --no-cache-dir -c /tmp/build/requirements-dev.lock "/tmp/build[api]" \
    && rm -rf /tmp/build

# The trained model and its metrics are baked into the image: one image = one model version.
COPY artifacts/model.joblib /opt/model/model.joblib
COPY reports/metrics.json /opt/model/metrics.json
ENV MODEL_PATH=/opt/model/model.joblib \
    METRICS_PATH=/opt/model/metrics.json

CMD ["acr.api.app.handler"]
