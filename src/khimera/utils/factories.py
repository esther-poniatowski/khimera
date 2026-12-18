"""
khimera.utils.factories
=======================

Utility classes and functions for creating default objects.

Warning
-------
When using `VT` as a generic type in `Type[VT]`, it is assumed to represent a *concrete* class.
Abstract base classes (ABCs) do not qualify because they are not instantiable.

See Also
--------
beartype.door.is_bearable(obj: object, hint: object) -> bool
    Performs runtime type checking against the specified type hint, including nested structures. It
    checks both the overall structure and the types of the items within that structure.

    It can be safely called in place of the following builtins, with type hints instead of types:

    - `isinstance()`, with the same exact parameters in the same exact order.
    - `issubclass()`, by replacing the superclass(es) to be tested against with `type[{cls}]` type
      hint.

    Strategies: The tradeoff between overhead and completeness is governed by a sampling approach
    for type checking containers. The type-checking strategy (i.e., `BeartypeStrategy`) dictates how
    many items are type-checked at each nesting level of each container.

    - `BeartypeStrategy.01` (default): Constant-time strategy (O(1)), type-checking a single
      randomly selected item of each container.
    - `BeartypeStrategy.0n`: Linear-time strategy (O(n)), type-checking all items of a container.

    Here, the default strategy is used, which implies that containers should have homogeneous
    elements when nested in `TypeConstrainedList` or `TypeConstrainedDict` instances. Erroneous
    mixed types might not be detected.
"""

import copy
from collections import UserDict, UserList
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    Iterable,
    List,
    Optional,
    Self,
    SupportsIndex,
    Tuple,
    TypeVar,
    cast,
    overload,
)

from beartype.door import is_bearable

if TYPE_CHECKING:
    from _typeshed import SupportsKeysAndGetItem

KT = TypeVar("KT")
"""Type variable for the key type of a dictionary."""

VT = TypeVar("VT")
"""Type variable for the value type of a dictionary or list."""

K2 = TypeVar("K2")
"""Type variable for the key type of the other operand of a union."""

V2 = TypeVar("V2")
"""Type variable for the value type of the other operand of a union."""


# --- Type Utilities -------------------------------------------------------------------------------


def error_message(item: Any, expected_type: object, spec: Optional[str] = None) -> str:
    """Generate an error message for an invalid item.

    Arguments
    ---------
    item : Any
        Item to check the type of.
    expected_type : object
        Expected type for the item, under the form of a single type or a complex type hint.
    spec : str, optional
        Specification of the item, used to generate a more informative error message.
    """
    actual_type = type(item).__name__
    expected = (
        expected_type.__name__
        if hasattr(expected_type, "__name__")  # class type
        else str(expected_type)  # complex type hint
    )
    return f"Invalid {spec} type: got {actual_type} instead of {expected}"


def _fits(value: object, hint: object) -> bool:
    """Check whether a value agrees with a type or a type hint."""
    # The containers receive their hint as an `object`, which Beartype rejects since the version
    # 0.23: it then expects a `TypeForm`. The older versions accept the call.
    return is_bearable(value, hint)  # type: ignore[arg-type, unused-ignore]


# --- Type-Constrained List ------------------------------------------------------------------------


class TypeConstrainedList(UserList[VT], Generic[VT]):
    """
    List subclass that constrains the type of its elements.

    Each operation that introduces an element checks its type, and raises a `TypeError` before any
    change. A slice, a sum, a repetition or a copy is a list of the same class under the same
    constraint.

    Arguments
    ---------
    value_type : object
        Allowed type(s) for the list elements, under the form of a single type of a complex type
        hint. Multiple types can be allowed using a Union type.
    data : List[VT]
        Underlying list data, inherited from `UserList`.

    Examples
    --------
    Create an empty list constrained to contain only integers:

    >>> l = TypeConstrainedList(int)
    >>> l.append(1)
    >>> l.append('2')
    Traceback (most recent call last):
        ...
    TypeError: Invalid value type: got str instead of int

    Create a type contained list directly populated with elements:

    >>> l = TypeConstrainedList(int, [1, 2, 3])
    >>> l.append(3.0)
    Traceback (most recent call last):
        ...
    TypeError: Invalid value type: got float instead of int

    Allowing multiple types:

    >>> from typing import Union
    >>> l = TypeConstrainedList(Union[int, float], [1, 2.0, 3])

    Allow complex types with expressive type hints:

    >>> from typing import Union
    >>> l = TypeConstrainedList(Union[str, List[str]], ['a', ['b', 'c']])

    See Also
    --------
    collections.UserList
    """

    def __init__(self, value_type: object, data: Iterable[VT] = ()):
        """
        Initialize the list with the type of its elements.

        Arguments
        ---------
        value_type : object
            Expected type(s) or type hint (including Union types) for the list elements.
        data : Iterable[VT], optional
            Initial data to populate the list with.
        """
        self.value_type = value_type
        super().__init__()  # initialize with empty list
        if data:  # populate with initial data
            self.extend(data)

    def _derive(self, items: List[VT]) -> Self:
        """Build a list of the same class, under the same constraint, from items of this list.

        Arguments
        ---------
        items : List[VT]
            Storage of the new list, which holds items already checked.

        Returns
        -------
        Self
            New list.
        """
        # `UserList` calls the class with the items alone, but this class expects the type first,
        # and a subclass is free to fix it. A copy carries the type in both cases.
        derived = copy.copy(self)
        derived.data = items
        return derived

    def is_valid(self, value: Any) -> bool:
        """
        Check if the value is of the correct type, matched against the `value_type` attribute.

        See Also
        --------
        beartype.door.is_bearable(obj: object, hint: object) -> bool
        """
        return _fits(value, self.value_type)

    @overload
    def __getitem__(self, i: SupportsIndex) -> VT: ...

    @overload
    def __getitem__(self, i: slice) -> Self: ...

    def __getitem__(self, i: SupportsIndex | slice) -> VT | Self:
        """Override the `list` getter method to keep the constraint in a slice."""
        if isinstance(i, slice):
            return self._derive(self.data[i])
        return self.data[i]

    @overload
    def __setitem__(self, key: SupportsIndex, value: VT) -> None: ...

    @overload
    def __setitem__(self, key: slice, value: Iterable[VT]) -> None: ...

    def __setitem__(self, key: SupportsIndex | slice, value: VT | Iterable[VT]) -> None:
        """
        Override the `list` setter method to constrain the type of the assigned value.

        Arguments
        ---------
        key : Union[SupportsIndex, slice]
            Index or slice to assign the value to.
        value : Union[VT, Iterable[VT]]
            Value to assign to the index or slice.
        """
        if isinstance(key, slice):  # check values in slice
            if not isinstance(value, Iterable):
                raise TypeError("For slice assignment, value must be an iterable")
            value = list(value)  # the check would consume an iterator before the assignment
            for item in value:
                if not self.is_valid(item):
                    raise TypeError(self.error_message(item))
        else:  # check single item
            if not self.is_valid(value):
                raise TypeError(self.error_message(value))
        # The checks above make the types of `key` and `value` agree, which mypy cannot infer.
        super().__setitem__(key, value)  # type: ignore[index, assignment]

    def append(self, item: VT) -> None:
        """Override the append method of `list` to constrain the type of the appended value."""
        if not self.is_valid(item):
            raise TypeError(self.error_message(item))
        super().append(item)

    def extend(self, other: Iterable[VT]) -> None:
        """Override the extend method of `list` to constrain the types of the extended values."""
        values = list(other)  # the check would consume an iterator before the extension
        for value in values:
            if not self.is_valid(value):
                raise TypeError(self.error_message(value))
        super().extend(values)

    def insert(self, i: int, item: VT) -> None:
        """Override the insert method of `list` to constrain the type of the inserted value."""
        if not self.is_valid(item):
            raise TypeError(self.error_message(item))
        super().insert(i, item)

    def copy(self) -> Self:
        """Override the copy method of `list` to keep the constraint."""
        return copy.copy(self)

    def __add__(self, other: Iterable[VT]) -> Self:
        """Override `+` to constrain the types of the added values and of the result."""
        result = self.copy()
        result.extend(other)
        return result

    def __radd__(self, other: Iterable[VT]) -> Self:
        """Override the reflected `+`, for a left operand such as a `list`."""
        result = self._derive([])
        result.extend(other)
        result.data += self.data
        return result

    def __iadd__(self, other: Iterable[VT]) -> Self:
        """Override `+=` to constrain the types of the added values."""
        self.extend(other)
        return self

    def __mul__(self, n: int) -> Self:
        """Override `*` to keep the constraint in the repeated list."""
        return self._derive(self.data * n)

    __rmul__ = __mul__

    def error_message(self, item: Any) -> str:
        """Generate an error message for an invalid item."""
        return error_message(item, self.value_type, spec="value")


# --- Type-Constrained Containers ------------------------------------------------------------------


class TypeConstrainedDict(UserDict[KT, VT], Generic[KT, VT]):
    """
    Dictionary subclass that constrains the types of keys and values.

    Each operation that introduces a pair checks its types, and raises a `TypeError` before any
    change. A union or a copy is a dictionary of the same class under the same constraints.

    Arguments
    ---------
    key_type : object
        Allowed type(s) for the dictionary keys, under the form of a single type of a complex type
        hint. Multiple types can be allowed using a Union type.
    value_type : object
        Allowed type(s) for the dictionary values.
    data : Dict[KT, VT]
        Underlying dictionary data, inherited from `UserDict`.

    Examples
    --------
    Create an empty dictionary with string keys and integer values:

    >>> d = TypeConstrainedDict(str, int)
    >>> d['a'] = 1
    >>> d['b'] = '2'
    Traceback (most recent call last):
        ...
    TypeError: Invalid value type: got str instead of int

    Create a dictionary directly populated with elements:

    >>> d = TypeConstrainedDict(str, int, {'a': 1, 'b': 2})
    >>> d['c'] = 3.0
    Traceback (most recent call last):
        ...
    TypeError: Invalid value type: got float instead of int

    Allow multiple types for keys and values:

    >>> from typing import Union
    >>> d = TypeConstrainedDict(Union[str, int], Union[int, float], {'a': 1, 2: 2.0})

    See Also
    --------
    collections.UserDict
    """

    def __init__(
        self,
        key_type: object,
        value_type: object,
        data: "Optional[SupportsKeysAndGetItem[KT, VT] | Iterable[Tuple[KT, VT]]]" = None,
    ):
        """
        Initialize the dictionary with the types of its keys and values.

        Arguments
        ---------
        key_type : object
            Expected type(s) or type hint (including Union types) for the dictionary keys.
        value_type : object
            Expected type(s) or type hint (including Union types) for the dictionary values.
        data : Mapping[KT, VT] or Iterable[Tuple[KT, VT]], optional
            Initial data to populate the dictionary with, in any form that `update` accepts.
        """
        self.key_type = key_type
        self.value_type = value_type
        super().__init__()  # initialize with empty dictionary
        if data:  # populate with initial data
            self.update(data)

    def is_valid_key(self, key: Any) -> bool:
        """
        Check if the key is of the correct type, matched against the `key_type` attribute.

        See Also
        --------
        beartype.door.is_bearable(obj: object, hint: object) -> bool
        """
        return _fits(key, self.key_type)

    def is_valid_value(self, value: Any) -> bool:
        """Check if the value is of the correct type, matched against the `value_type` attribute."""
        return _fits(value, self.value_type)

    def __setitem__(self, key: KT, value: VT) -> None:
        """Override `dict` setter method to constrain the types of the assigned key and value."""
        if not self.is_valid_key(key):
            raise TypeError(self.error_message_key(key))
        if not self.is_valid_value(value):
            raise TypeError(self.error_message_value(value))
        super().__setitem__(key, value)

    def update(
        self,
        other: "SupportsKeysAndGetItem[KT, VT] | Iterable[Tuple[KT, VT]]" = (),
        /,
        **kwargs: VT,
    ) -> None:
        """Override `dict` update method to constrain the types of the updated keys and values.

        Arguments
        ---------
        other : Mapping[KT, VT] or Iterable[Tuple[KT, VT]], optional
            Source of the new pairs, read as by `dict.update`: an object with a method `keys`, such
            as any mapping, or an iterable of key-value pairs, such as a generator.
        **kwargs : Dict[KT, VT]
            Key-value pairs to update the dictionary with.

        See Also
        --------
        collections.MutableMapping.update
            Original method documentation, using `overload` to provide various type signatures.
            See mypy issue  #1430.
        """
        # The pairs are read once, since the check would consume an iterator before the update.
        pairs: List[Tuple[Any, Any]]
        if hasattr(other, "keys"):
            keyed = cast("SupportsKeysAndGetItem[KT, VT]", other)
            pairs = [(key, keyed[key]) for key in keyed.keys()]
        else:
            pairs = list(other)
        pairs += kwargs.items()
        for key, value in pairs:
            if not self.is_valid_key(key):
                raise TypeError(self.error_message_key(key))
            if not self.is_valid_value(value):
                raise TypeError(self.error_message_value(value))
        super().update(pairs)

    @overload
    def __or__(self, other: UserDict[KT, VT] | dict[KT, VT]) -> Self: ...

    @overload
    def __or__(self, other: UserDict[K2, V2] | dict[K2, V2]) -> UserDict[KT | K2, VT | V2]: ...

    def __or__(self, other: Any) -> Any:
        """Override `|` to constrain the types of the united pairs and of the result."""
        if not isinstance(other, (dict, UserDict)):
            return NotImplemented
        united = copy.copy(self)
        united.update(other)
        return united

    @overload
    def __ror__(self, other: UserDict[KT, VT] | dict[KT, VT]) -> Self: ...

    @overload
    def __ror__(self, other: UserDict[K2, V2] | dict[K2, V2]) -> UserDict[KT | K2, VT | V2]: ...

    def __ror__(self, other: Any) -> Any:
        """Override the reflected `|`, for a left operand such as a `dict`."""
        if not isinstance(other, (dict, UserDict)):
            return NotImplemented
        united = copy.copy(self)
        united.data = {}
        united.update(other)
        united.data.update(self.data)
        return united

    def _absorb(self, other: Any) -> Any:
        """Add the pairs of another source in place, and check their types.

        Arguments
        ---------
        other : Any
            Source of the pairs, in any form that `update` accepts.

        Returns
        -------
        Any
            The dictionary itself.
        """
        self.update(other)
        return self

    # `UserDict` gives `|=` more operands than `|`, so no signature of a method agrees with both.
    __ior__ = _absorb

    def error_message_key(self, item: Any) -> str:
        """Generate an error message for an invalid key."""
        return error_message(item, self.key_type, spec="key")

    def error_message_value(self, item: Any) -> str:
        """Generate an error message for an invalid value."""
        return error_message(item, self.value_type, spec="value")
