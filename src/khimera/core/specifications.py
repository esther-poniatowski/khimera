"""
khimera.core.specifications
===========================

Base classes representing constraints specifications for components within a plugin model.

See Also
--------
khimera.components
    Module defining base and specialized components for plugins.
khimera.core.dependencies
    Module defining dependency specifications for plugin components.
khimera.plugins.declare.PluginModel
    Class defining the structure of a plugin model, including its fields and dependencies.
khimera.plugins.create.Plugin
    Class representing a plugin instance, which is a collection of components that adhere to a
    plugin model.
khimera.utils.mixins.DeepCopyable
    Mixin class for creating deep copies of objects.
khimera.utils.mixins.DeepComparable
    Mixin class for comparing objects by deep comparison.
"""

from abc import ABC, abstractmethod
from typing import Optional, Type, TypeVar, Generic

from khimera.utils.mixins import DeepCopyable, DeepComparable
from khimera.core.components import Component

# --- Abstract Specifications ----------------------------------------------------------------------


O = TypeVar("O")
"""Type variable for an object to be validated (component, full plugin...)."""


class Spec(ABC, Generic[O], DeepCopyable, DeepComparable):
    """
    Base class representing constraints specifications for plugin components within a plugin model.

    Parameters
    ----------
    name : str
        Unique name of the Spec in the plugin model.
    description : str, optional
        Description of the Spec.
    """

    def __init__(self, name: str, description: Optional[str] = None):
        self.name = name
        self.description = description

    def __str__(self) -> str:
        return f"{type(self).__name__}('{self.name}'): {self.description}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}('{self.name}')"

    @abstractmethod
    def validate(self, obj: O) -> bool:
        """
        Validates a candidate object against the Spec. To be implemented by subclasses.

        Arguments
        ---------
        obj : O
            Candidate object to validate (usually, single component or full plugin, depending on the
            subclass).

        Returns
        -------
        bool
            Whether the candidate object satisfies the specification.
        """


# --- Field Specifications -------------------------------------------------------------------------


C = TypeVar("C", bound=Component)
"""Type variable for a component to a plugin instance."""


class FieldSpec(Spec[C], Generic[C]):
    """
    Specification of a field in the plugin that is supported by the host application.

    Parameters
    ----------
    name : str
        Unique name of the field.
    required : bool, optional
        Whether at least one component is required in the plugin under this name.
    unique : bool, optional
        Whether the component must be unique in the plugin.
    description : str, optional
        Human-readable description of the field.
    """

    COMPONENT_TYPE: Type[C]
    """Type of the component associated with the specification."""

    def __init__(
        self,
        name: str,
        required: bool = False,
        unique: bool = False,
        description: Optional[str] = None,
    ):
        super().__init__(name=name, description=description)
        self.required = required
        self.unique = unique

    def __str__(self) -> str:
        return f"{type(self).__name__}('{self.name}'): {self.description}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}('{self.name}')"

    @abstractmethod
    def validate(self, obj: C) -> bool:
        """Validate one component against the specification (narrower signature)."""

    @property
    def category(self) -> Optional[Type[Component]]:
        """
        Category of the specification.

        Returns
        -------
        Type[Component] or None

        Notes
        -----
        The `category` property is used during filtering and validation processes. For consistency
        across the `Spec` classes, it returns `None` if the `COMPONENT_TYPE` class attribute is not
        set by the subclass.
        """
        return getattr(self, "COMPONENT_TYPE", None)
