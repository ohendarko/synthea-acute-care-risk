# ADR-0001: Free-plan project account in us-east-2

- Status: Accepted
- Date: 2026-12-16

## Context
Two AWS accounts were available: an older paid account with no credits, and a new-experience
free-plan project account with credits and an automatic upgrade to Paid at expiry.
The new-experience account assigns the Region from the contact address and does not allow changing it.

## Decision
Build in the free-plan project account. Use its assigned Region, us-east-2, everywhere.
Authenticate the CLI with `aws login` (temporary credentials), not long-lived access keys.

## Consequences
- Credits cover build costs; a cost budget with email alerts guards spend.
- Data is synthetic, so hosting outside Canada carries no privacy risk.
- If a needed feature is blocked (first test: `cdk bootstrap`), activate advanced features
  and record a new ADR.
