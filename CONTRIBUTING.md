# Contributing to CasePeel

A pair of small functions and a passing input make a useful issue. Include the Python version, exact command, expected result and observed output. Remove private data from reports and examples.

## Development

Run the checks from the repository root.

```sh
python3 -m unittest discover -v
python3 -m casepeel demo
```

The core test suite uses only Python's standard library. Git is needed for the version comparison test. Ruff is optional for formatting and linting.

```sh
ruff format casepeel tests examples
ruff check casepeel tests examples
```

For a new mutation, add a small deterministic test showing the old search missed a valid difference. Keep input order stable, respect the shared budget and cover the case where the reference rejects a variant. For CLI changes, include the exit code and a test for paths with spaces.

Small pull requests are welcome. Contributions use the project's MIT license.
