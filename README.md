# Analog Canvas PDKs

This repository is the home for redistributable open process design kit (PDK) packages used by [Analog Canvas](https://github.com/cascode-ai/analog-canvas). Each package identifies the upstream revision, the files used by the simulator, and the numerical references that qualify those files.

## Admission

- Include only open PDK assets with verified redistribution terms. Check the model cards, compiled modules, supporting files and reference data separately.
- Retain the original licenses, notices and attribution. Record the upstream URL, immutable revision and file hashes. Identify any local patches or generated adapters separately from upstream sources.
- Keep restricted foundry material, private designs, credentials and local installation paths out of this public repository, including issues, pull requests and build logs.

## Release contract

- Version each process independently. Publish an immutable archive and its SHA-256 digest for each version. A changed archive requires a new version.
- Record the device identities, supported sections, simulator build, test inputs, tolerances and independent numerical references. A model loading successfully does not qualify its electrical behavior.
- The consuming application pins a specific version and digest. Verify the archive before building, fail on a mismatch and preserve the previous pin for rollback. A moving branch or latest release is not a reproducible input.
- Serve verified browser assets with the application so a simulation can run without a GitHub connection once the required assets are available locally.

See the [Analog Canvas process package contract](https://github.com/cascode-ai/analog-canvas/blob/main/docs/specs/process-packages.md) for the device interface and validation requirements.
