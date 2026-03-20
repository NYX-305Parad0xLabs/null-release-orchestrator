# Provenance

Every manifest must include `ReleaseProvenance` metadata (commit, builder, environment, timestamp). `ProvenanceService` enforces this before persistence so exports carry a reproducible source trace, and missing provenance now stops manifest creation.
