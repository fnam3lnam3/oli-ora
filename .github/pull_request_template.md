## Type
- [ ] Code or documentation
- [ ] Performance data contribution (`data/<pseudonym>/<YYYY-MM>/`)

## For data contributions
- [ ] Pseudonymized with `eam pseudonymize` using a private salt that is not committed
- [ ] Metadata only: no message bodies, prompts, client or personal data, credentials
- [ ] `MANIFEST.yaml` completed; `python scripts/validate_data.py` passes
- [ ] The organization's Principal approved this contribution

## For all changes
- [ ] `python scripts/boundary_check.py` passes
- [ ] `pytest -q` passes
