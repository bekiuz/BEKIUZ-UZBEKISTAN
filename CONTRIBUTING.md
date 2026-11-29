# Contributing

Thanks for helping build BEKIUZ UZBEKISTAN.

## Before opening a change

- Keep one feature or fix per pull request.
- Explain the geographic source and license for any new map data.
- Do not commit secrets, API keys, private tokens, or personal data.
- Do not add large raw elevation rasters or country-scale extracts directly to Git.
- Keep generated output separate from source datasets.
- Include reproducible steps and a short test note.

## Geographic accuracy

When adding a place, boundary, road, river, or landmark:

1. Cite the source dataset.
2. Preserve its source name and retrieval date.
3. Avoid presenting approximate geometry as survey-grade accuracy.
4. Flag missing or uncertain information in documentation.

## Code style

- Python: standard library for small utilities; add dependencies only when needed.
- Use clear names and type hints where practical.
- Fail with actionable error messages.
- Document coordinate systems and units explicitly.
