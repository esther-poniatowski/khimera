"""
khimera.discovery.find
======================

Discovers plugins on the host application side.
"""

from abc import ABC, abstractmethod
import importlib.metadata
from typing import Iterator, Optional, List

from khimera.utils.factories import TypeConstrainedList
from khimera.plugins.declare import PluginModel
from khimera.plugins.create import Plugin
from khimera.exceptions import PluginNotFoundError, AmbiguousLookupError

# --- Plugin Entry Point ---------------------------------------------------------------------------


class PluginEntryPoint:
    """
    Represents an entry point for a plugin in the host application, inspired by the `EntryPoint`
    class from `importlib.metadata`.

    Parameters
    ----------
    name : str
        Name of the entry point.
    value : str
        Reference pointing to a `Plugin` instance. Format: ``package.module:object``.

    Examples
    --------
    Consider the following plugin package structure:

    .. code-block:: none

        path/to/project/
        ├── my_package/
        │   ├── __init__.py
        │   └── plugins.py
        └── ...

    The `plugins.py` module contains the following `Plugin` object:

    .. code-block:: python

        from khimera.plugins.create import Plugin
        from host_app.models import MyPluginModel

        my_plugin = Plugin(
            name='my_plugin',
            version='0.1.0',
            model=MyPluginModel,
            ...
        )

    Create a plugin entry point for this plugin:

    >>> entry_point = PluginEntryPoint(path='path/to/package', value='my_package.plugins:MyPlugin')

    Load the referenced plugin object:

    >>> plugin = entry_point.load()
    >>> print(plugin)
    Plugin(name='my_plugin', version='0.1.0', model=MyPluginModel, ...)

    Notes
    -----
    This class is inspired by the `EntryPoint` class from the `importlib.metadata` module.

    - Shared attributes: `name`, `value`, `module`, `attr`, `load`.
    - Omitted attributes: `name`, `group` (relevant for entry points specified in `pyproject.toml`).
    - New attributes: `path` (custom directory path to the plugin package).

    """

    def __init__(self, name: str, value: str):
        self.name = name
        self.value = value
        self.module, self.attr = value.split(":")

    def load(self) -> Plugin:
        """
        Dynamically imports and returns the referenced `Plugin` object.

        Returns
        -------
        Plugin
            Referenced `Plugin` object.
        """
        module = importlib.import_module(self.module)
        plugin: Plugin = getattr(module, self.attr)
        return plugin


# --- Abstract Strategy - PluginFinder -------------------------------------------------------------


class PluginFinder(ABC):
    """
    Abstract base class for plugins discovery strategies for the host application.

    Examples
    --------
    Initialize a plugin finder to discover plugins from the `pyproject.toml` files:

    >>> finder = FromInstalledFinder(app_name='myapp')

    Discover the plugins provided by the installed packages for the host application:

    >>> finder.discover()

    Filter the discovered plugins by model:

    >>> plugins = finder.filter(model=MyPluginModel)
    >>> print(plugins)
    [Plugin(name='my_plugin', version='0.1.0', ...), ...]

    Get a specific plugin by name and version:

    >>> plugin = finder.get(name='my_plugin', version='0.1.0')
    >>> print(plugin)
    Plugin(name='my_plugin', version='0.1.0', ...)

    Notes
    -----
    The plugin discovery mechanism is designed to be comprehensive and to collect as many plugins as
    possible before selecting them, validating them, or resolving conflicts between them.

    To do so, all the plugins are stored in a list rather than a dictionary. Thus, plugins are not
    named, which allows to store multiple plugins of the same name but different versions.
    """

    def __init__(self) -> None:
        self.plugins: TypeConstrainedList[Plugin] = TypeConstrainedList(Plugin)
        """All the discovered plugins."""

    @abstractmethod
    def discover(self) -> None:
        """Discovers plugins by implementing the discovery strategy."""

    def store(self, plugin: Plugin) -> None:
        """
        Stores a discovered plugin.

        Notes
        -----
        Type checking is performed automatically by the `TypeConstrainedList` class.
        """
        self.plugins.append(plugin)

    def __iter__(self) -> Iterator[Plugin]:
        """Iterates over the discovered plugins."""
        return iter(self.plugins)

    def get(self, name: str, version: Optional[str] = None) -> List[Plugin]:
        """
        Get all plugins matching *name* and optionally *version*.

        Arguments
        ---------
        name : str
            Name of the plugin to get.
        version : str, optional
            Version of the plugin to get.

        Returns
        -------
        List[Plugin]
            Plugins matching the criteria (may be empty).
        """
        return [
            plugin
            for plugin in self.plugins
            if plugin.name == name and (version is None or plugin.version == version)
        ]

    def get_one(self, name: str, version: Optional[str] = None) -> Plugin:
        """
        Get exactly one plugin matching *name* and optionally *version*.

        Arguments
        ---------
        name : str
            Name of the plugin to get.
        version : str, optional
            Version of the plugin to get.

        Returns
        -------
        Plugin
            The single matching plugin.

        Raises
        ------
        PluginNotFoundError
            If no plugin matches.
        AmbiguousLookupError
            If multiple plugins match.
        """
        found = self.get(name, version)
        if not found:
            raise PluginNotFoundError(
                f"No plugin found with name='{name}'"
                + (f", version='{version}'" if version else "")
            )
        if len(found) > 1:
            versions = [p.version for p in found]
            raise AmbiguousLookupError(
                f"Multiple plugins found with name='{name}': versions {versions}. "
                "Use get() to retrieve all, or specify a version."
            )
        return found[0]

    # The public name is that of the same operation in `PluginModel` and `Plugin`.
    def filter(  # pylint: disable=disallowed-name
        self, model: Optional[PluginModel]
    ) -> List[Plugin]:
        """
        Filter the discovered plugins by model.

        Arguments
        ---------
        model : PluginModel
            Plugin model specifying the expected structure and components of the plugins.
            If not provided, all the plugins are considered regardless of the model they adhere to.
        """
        if model is None:
            # The stored `TypeConstrainedList` is a sequence but not a `list`.
            return self.plugins  # type: ignore[return-value]
        return [plugin for plugin in self.plugins if plugin.model == model]
