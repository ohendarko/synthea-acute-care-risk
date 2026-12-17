# ADR-0005: Athena workgroup does not override client-side settings

- Status: Accepted
- Date: 2026-12-17

## Context
With "override client-side settings" on, Athena rejects CTAS queries that set
external_location, and writes CTAS output under the workgroup results location instead.
Our results bucket expires objects after 7 days, so curated tables would be deleted.

## Decision
Turn the override off. Keep the per-query bytes-scanned cap, which applies to every query
in the workgroup regardless of this setting. CTAS writes to s3://<data-bucket>/curated/<table>/.

## Consequences
- Curated tables live in the data bucket at stable, known paths.
- Normal queries still use the workgroup results location, because our runner sets none.
- A client could choose its own results location; acceptable for a single-user project.
