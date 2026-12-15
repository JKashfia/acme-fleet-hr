"""Examples on every operation of the OpenAPI document (SRS-DOC-01).

Each body model carries an example. This fills in each operation's request
example and success response example from those, so every endpoint shows
them in /docs and in docs/api/openapi.json. Error examples are added per
route with app.core.errors.error_responses.
"""

from typing import Any

from fastapi import FastAPI

_PAGE_FIELDS = {"items", "page", "page_size", "total"}


def _example(schema: dict[str, Any], components: dict[str, Any]) -> Any | None:
    """An example for a schema: its own, or one built for a paged list."""
    if "$ref" in schema:
        schema = components.get(schema["$ref"].rsplit("/", 1)[-1], {})
    if schema.get("examples"):
        return schema["examples"][0]
    properties = schema.get("properties", {})
    if set(properties) == _PAGE_FIELDS:
        item = _example(properties["items"].get("items", {}), components)
        if item is not None:
            return {"items": [item], "page": 1, "page_size": 20, "total": 1}
    return None


def _fill(content: dict[str, Any], components: dict[str, Any]) -> None:
    media = content.get("application/json")
    if not media or "example" in media or "examples" in media:
        return
    example = _example(media.get("schema", {}), components)
    if example is not None:
        media["example"] = example


def add_operation_examples(document: dict[str, Any]) -> dict[str, Any]:
    components = document.get("components", {}).get("schemas", {})
    for operations in document.get("paths", {}).values():
        for operation in operations.values():
            if "requestBody" in operation:
                _fill(operation["requestBody"].get("content", {}), components)
            for status, response in operation.get("responses", {}).items():
                if status.startswith("2"):
                    _fill(response.get("content", {}), components)
    return document


def install_openapi_examples(app: FastAPI) -> None:
    """Build the document once, with operation examples added."""
    build = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            add_operation_examples(build())
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]
