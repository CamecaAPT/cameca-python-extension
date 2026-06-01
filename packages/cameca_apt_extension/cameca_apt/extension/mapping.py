from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import asdict, is_dataclass
from typing import (
    TYPE_CHECKING,
    Any,
    TypeAlias,
    TypeVar,
    get_args,
    get_origin,
    get_type_hints,
    overload,
)

if TYPE_CHECKING:
    from typing import TypeIs

    from _typeshed import DataclassInstance


def to_camel_case(value: str) -> str:
    """Converts snake_case to camelCase"""
    words = [x for x in value.split("_") if any(x.strip())]
    if not any(words):
        return value
    return words[0] + "".join(word.capitalize() for word in words[1:])


def to_snake_case(value: str) -> str:
    """Converts camelCase or PascalCase to snake_case"""
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", value)
    return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


T = TypeVar("T")
KeyTransformer: TypeAlias = Callable[[str], str]


def prepare_rpc(value: Any) -> Any:
    dict_like = _get_dict_like(value)
    if dict_like is not None:
        return transform_keys(dict_like, to_camel_case)
    return value


def _get_dict_like(value: Any) -> dict | None:
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    if isinstance(value, dict):
        return value
    return None


@overload
def typed_from_rpc(cls: type[T], data: dict) -> T: ...
@overload
def typed_from_rpc(cls: type[T], data: list) -> list[T]: ...
def typed_from_rpc(cls: type[T], data: dict | list) -> T | list[T]:
    return to_typed(cls, transform_keys(data, to_snake_case))


@overload
def transform_keys(data: dict, transformer: KeyTransformer) -> dict: ...
@overload
def transform_keys(data: list, transformer: KeyTransformer) -> list: ...
def transform_keys(data: dict | list, transformer: KeyTransformer) -> dict | list:
    if isinstance(data, dict):
        return {transformer(k): transform_keys(v, transformer) for k, v in data.items()}
    elif isinstance(data, list):
        return [transform_keys(item, transformer) for item in data]
    return data


@overload
def to_typed(cls: type[T], data: dict) -> T: ...
@overload
def to_typed(cls: type[T], data: list) -> list[T]: ...
def to_typed(cls: type[T], data: dict | list) -> T | list[T]:
    """Maps a JSON parsed object to dataclasses

    The provided dataclass type maps to the top level dict,
    or if a list is provided, the type of each element in the
    top level dict
    """
    hints = get_type_hints(cls)
    kwargs: dict[str, DataclassInstance | list[DataclassInstance]] = {}
    if isinstance(data, dict):
        for key, value in data.items():
            hint = hints.get(key)
            origin = get_origin(hint)
            args = get_args(hint)
            if _is_dataclass_type(hint) and isinstance(value, dict):
                kwargs[key] = to_typed(hint, value)
            elif (
                origin is list
                and args
                and _is_dataclass_type(args[0])
                and isinstance(value, list)
            ):
                kwargs[key] = [to_typed(args[0], item) for item in value]
            else:
                kwargs[key] = value
        return cls(**kwargs)
    elif isinstance(data, list):
        return [to_typed(cls, i) for i in data]
    return data


def serialize_dtype(dt):
    if dt.names is not None:
        return dt.descr
    return dt.str


def _is_dataclass_type(obj: Any | None) -> "TypeIs[type[DataclassInstance]]":  # noqa: UP037
    return is_dataclass(obj) and isinstance(obj, type)
