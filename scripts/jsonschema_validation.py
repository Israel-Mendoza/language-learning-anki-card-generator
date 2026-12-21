"""Shared Draft 2020-12 JSON Schema validation helper."""
import json
from pathlib import Path

from jsonschema.exceptions import SchemaError
from jsonschema.validators import validator_for


def validate_instance(instance, schema_path):
    """Return readable validation errors for an instance/schema pair."""
    schema_path = Path(schema_path)
    try:
        schema = json.loads(schema_path.read_text(encoding="utf8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cannot load schema {schema_path}: {exc}"]
    validator_class = validator_for(schema)
    try:
        validator_class.check_schema(schema)
    except SchemaError as exc:
        return [f"invalid schema {schema_path}: {exc.message}"]
    errors = sorted(validator_class(schema).iter_errors(instance), key=lambda err: tuple(str(x) for x in err.absolute_path))
    result = []
    for error in errors:
        location = "$" + "".join(f"[{part!r}]" if isinstance(part, str) else f"[{part}]" for part in error.absolute_path)
        result.append(f"{schema_path.name} {location}: {error.message}")
    return result
