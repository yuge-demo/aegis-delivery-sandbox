# Synthetic delivery-gate sandbox

All files in this repository are test fixtures. It contains no project history,
source code, or production approval material. The synthetic gate checks review
signatures against the current PR commit. The protected workflow publishes through a dedicated GitHub App. SQLite
approval history lives on the protected `sandbox-ledger` branch. The App
writes with a blob precondition, and ordinary Actions jobs can only provide
the deliberately wrong-source status used to validate branch protection.

Synthetic normal delivery candidate.

Second synthetic revision.
