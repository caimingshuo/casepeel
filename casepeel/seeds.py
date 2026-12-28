"""Read literal call arguments under Python assert statements without importing test files."""

import ast
import tokenize


def from_tests(paths, name):
    found = []
    for path in paths:
        with tokenize.open(path) as source:
            tree = ast.parse(source.read(), filename=str(path))
        for assertion in ast.walk(tree):
            if not isinstance(assertion, ast.Assert):
                continue
            for call in ast.walk(assertion.test):
                if not isinstance(call, ast.Call) or call.keywords:
                    continue
                func = call.func
                if not (
                    (isinstance(func, ast.Name) and func.id == name)
                    or (isinstance(func, ast.Attribute) and func.attr == name)
                ):
                    continue
                try:
                    args = [ast.literal_eval(arg) for arg in call.args]
                except (ValueError, TypeError):
                    continue
                found.append(args)
    if not found:
        raise ValueError(f"no literal positional calls to {name} in assert statements")
    return found
