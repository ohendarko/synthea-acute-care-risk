#!/bin/bash
# Generates the synthetic population for this project.
# Reproducible given the same jar (SHA-256 in README), seeds, reference date and population.
set -euo pipefail

JAR="${JAR:-tools/synthea-with-dependencies.jar}"
POPULATION="${POPULATION:-50000}"
SEED="${SEED:-42}"
CLINICIAN_SEED="${CLINICIAN_SEED:-42}"
REFERENCE_DATE="${REFERENCE_DATE:-20261201}"
OUT_DIR="${OUT_DIR:-data/synthea}"

java -Xmx4g -jar "$JAR" \
  -p "$POPULATION" \
  -s "$SEED" \
  -cs "$CLINICIAN_SEED" \
  -r "$REFERENCE_DATE" \
  --exporter.baseDirectory "$OUT_DIR" \
  --exporter.csv.export true \
  --exporter.years_of_history 0 \
  --exporter.csv.included_files "patients.csv,encounters.csv,conditions.csv,observations.csv,medications.csv" \
  --exporter.fhir.export false \
  --exporter.hospital.fhir.export false \
  --exporter.practitioner.fhir.export false \
  Massachusetts
