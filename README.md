# ARCA: Artifact Records and Case Archive

An open format for storing and exchanging the results of forensic tools as one case: one package, normalized record types, the original data and its provenance always kept.

Status: draft v0.1.

## License

- Specification (`spec/`) and JSON Schemas (`schemas/`): [CC BY 4.0](LICENSE-SPEC)
- Code (`tools/`, `examples/`, `tests/`): [Apache-2.0](LICENSE)

Implementations of ARCA under any license, including closed source, are welcome.

| Path | Content |
| --- | --- |
| `spec/arca-0.1.md` | The specification |
| `schemas/0.1/` | JSON Schemas (so far: common definitions, `message`) |
| `examples/lava/` | Worked example: LEAPP LAVA output to an ARCA package, synthetic data only |
| `tools/` | Validation helpers |

All test and example data in this repository is synthetic.
