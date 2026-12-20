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
| `spec/fields.md` | Field reference: every field, required or optional, allowed values, schema version (generated from the schemas by `tools/gen_field_docs.py`, rebuilt automatically on schema changes) |
| `schemas/0.1/` | JSON Schemas: common definitions, record types (`message`, `call`, `contact`, `location`, `media`, `web_visit`, `app_usage`, `log_entry`, `event`, `finding`, `other`), manifest and `run.json`, derivation, `files.jsonl` line, journal event, `plugin.toml`, job file, `result.json`, log line, rejected line; timestamp encoding registry; `index.sql` (DDL of `index.sqlite`) |
| `examples/lava/` | Worked example: LEAPP LAVA output to an ARCA package, synthetic data only |
| `tools/arca_validate/` | Reference validator: `arca-validate <package> [--full]`, see its [README](tools/arca_validate/README.md) |
| `tools/` | Further helpers: field reference generator, message schema check |
| `DEPENDENCIES.md` | Third-party dependencies with version and license |

All test and example data in this repository is synthetic.
