# Schema versions

Each release is published as a `schema-vX.Y.Z` tag with a GitHub release; see [CHANGELOG.md](../CHANGELOG.md). Releases `schema-v0.2.0` to `schema-v0.4.0` were first published in the evidence-ledger-mcp repository and are preserved here unchanged.

The `$id` of schema v0.4.0 keeps its original namespace. It is an identifier, not a hosted endpoint: retrieve the schema from the versioned tag.

Version 0.5.0 uses this repository's versioned raw GitHub namespace for `$id`: `https://raw.githubusercontent.com/matthiaskloft/evidence-ledger-schema/schema-v0.5.0/evidence-ledger.schema.json`. Retrieve the schema from that versioned URL or the release tag. No GitHub Pages deployment or release attachment is required.

To migrate from v0.4.0, remove reserved `evidence_kind`; map `literature` to `evidence_type: reference` (or omit it). Convert reserved `analysis_output` records to the report structure and supply exact file hashes. Replace any free-form `derived_from` entries with record IDs and use it only for analysis records. Existing reference records without reserved fields remain valid. Change a private ledger's header to `0.5.0` only after all its records pass the new checks; do not bulk relabel older ledgers.

Server maintainers must explicitly update their pinned schema and implementation before accepting the new evidence types. A schema update alone does not add server support.

Version 0.5.1 is a documentation patch release with the same validation rules as v0.5.0. Its identifier is `https://raw.githubusercontent.com/matthiaskloft/evidence-ledger-schema/schema-v0.5.1/evidence-ledger.schema.json`. Existing v0.5.0 ledgers need no migration or header changes; keep using their pinned schema. New ledgers using the v0.5.1 schema should record `schema_version: "0.5.1"` in their header.

Version 0.5.2 is a documentation patch release with the same validation rules as v0.5.1. Its identifier is `https://raw.githubusercontent.com/matthiaskloft/evidence-ledger-schema/schema-v0.5.2/evidence-ledger.schema.json`. It defines the `relation` values and narrows `contrasts` to passages that conflict with the claim. Existing v0.5.0 and v0.5.1 ledgers remain valid under their pinned schema and need no header changes. Before changing a ledger's header to `0.5.2`, review its `contrasts` records: a passage that only qualifies the claim is now `partially_supports`. New ledgers using the v0.5.2 schema should record `schema_version: "0.5.2"` in their header.

Version 0.6.0 is a minor release that adds two optional fields: `private` in a record and `withheld` in an export header. Its identifier is `https://raw.githubusercontent.com/matthiaskloft/evidence-ledger-schema/schema-v0.6.0/evidence-ledger.schema.json`. No existing field, requirement or pattern changes, so every valid v0.5.2 ledger stays valid and needs no migration. Change a ledger's header to `0.6.0` only when it uses the new fields or its tools support them. Server maintainers must update their pinned schema and implementation before writing either field. The allowed names are a closed list: adding a name to `private` or `withheld` needs a new minor version, and older validators reject a file that uses it.

Version 0.7.0 is a minor release that adds `evidence_type: inference` and allows `derived_from` on inferences. Its identifier is `https://raw.githubusercontent.com/matthiaskloft/evidence-ledger-schema/schema-v0.7.0/evidence-ledger.schema.json`. Every valid v0.6.0 ledger stays valid and needs no migration. Change a ledger's header to `0.7.0` only when it uses the new type or its tools support it. An inference can lack `key` and `retrieved_via`, which every record had before, so server maintainers must update their pinned schema and implementation before accepting inferences.
