"""
khimera.core.components
=======================

Base classes for defining components in plugin models and instances.

See Also
--------
khimera.components
    Module defining specialized components for plugins.
khimera.utils.mixins.DeepCopyable
    Mixin class for creating deep copies of objects.
khimera.utils.mixins.DeepComparable
    Mixin class for comparing objects by deep comparison.
"""

from abc import ABC
from typing import Iterable, Optional, Type

from khimera.utils.factories import TypeConstrainedList
from khimera.utils.mixins import DeepCopyable, DeepComparable


class Component(ABC, DeepCopyable, DeepComparable):
    """
    Base class representing a component in a plugin, i.e. a unit of functionality or data that is
    supported by the host application.

    Parameters
    ----------
    name : str
        Unique name of the component in the plugin instance.
    description : str, optional
        Description of the component (e.g. purpose, usage).
    """

    def __init__(self, name: str, description: Optional[str] = None):
        self.name = name
        self.description = description
        self.plugin: Optional[str] = None
        """Plugin instance name to which the component is attached, once registered."""

    def __str__(self) -> str:
        return f"{type(self).__name__}('{self.name}'): {self.description}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}('{self.name}')"

    @property
    def category(self) -> Type["Component"]:
        """Category of the component."""
        return type(self)

    def attach(self, plugin_name: str) -> None:
        """Attach the component to a plugin instance."""
        self.plugin = plugin_name


class ComponentSet(TypeConstrainedList[Component]):
    """
    Container of components in a plugin instance, behaving like a type constrained list.

    Examples
    --------
    Create a component set with a list of components:

    >>> comp1 = Command(name='cmd1', func=lambda: print("Command 1"))
    >>> comp2 = Command(name='cmd2', func=lambda: print("Command 2"))
    >>> comp_set = ComponentSet([comp1, comp2])
    >>> comp_set
    ComponentSet([Command('cmd1'), Command('cmd2')])
    >>> comp_set[0]
    Command('cmd1')

    Create an empty component set and add components to it:

    >>> comp_set = ComponentSet()
    >>> comp_set
    ComponentSet([])
    >>> comp_set.append(Command(name='cmd3', func=lambda: print("Command 3")))
    >>> comp_set
    ComponentSet([Command('cmd3')])
    >>> comp_set.extend([Command(name='cmd4', func=lambda: print("Command 4")),
    ...                  Command(name='cmd5', func=lambda: print("Command 5")])
    >>> comp_set
    ComponentSet([Command('cmd3'), Command('cmd4'), Command('cmd5')])

    See Also
    --------
    khimera.utils.factories.TypeConstrainedList
        Factory class for creating type constrained lists.
    """

    def __init__(self, data: Optional[Iterable[Component]] = None) -> None:
        super().__init__(Component, () if data is None else data)

    def __str__(self) -> str:
        return f"{type(self).__name__}({[str(comp) for comp in self]})"

    def __repr__(self) -> str:
        return f"{type(self).__name__}({[repr(comp) for comp in self]})"
