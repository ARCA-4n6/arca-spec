# Dependencies

Every third-party dependency of the code in this repository, with pinned version and license. All licenses are compatible with Apache-2.0. Copyleft dependencies (GPL, AGPL, LGPL) need approval from the owner before they are added. No tool in this repository accesses the network at install or run time; install from a local wheel cache if the machine is offline.

## Runtime (`tools/arca_validate`)

| Package | Version | License | Why |
| --- | --- | --- | --- |
| jsonschema | 4.26.0 | MIT | JSON Schema validation (Draft 2020-12) |
| referencing | 0.37.0 | MIT | `$ref` resolution between the schemas; required by jsonschema |
| jsonschema-specifications | 2025.9.1 | MIT | Meta-schemas; required by jsonschema |
| rpds-py | 2026.11.1 | MIT | Persistent data structures; required by referencing |
| attrs | 26.1.0 | MIT | Required by jsonschema and referencing |
| typing-extensions | 4.16.0 | PSF-2.0 | Required by referencing on Python < 3.13 only |

Pinned in `requirements.txt`; `pyproject.toml` pins `jsonschema` directly.

## Standard library only

`tools/gen_field_docs.py`, the RFC 8785 canonicalization (`tools/arca_validate/jcs.py`) and the ZIP header access need no third-party packages.
