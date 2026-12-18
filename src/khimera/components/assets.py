"""
khimera.components.assets
=========================

Classes defining static resources (assets) in plugin models and instances.

See Also
--------
khimera.core.components.Component
    Abstract base class representing a component to a plugin instance.
khimera.core.specifications.FieldSpec
    Abstract base class for defining constraints and validations for components in a plugin
    model.
pathlib.Path
    Object-oriented filesystem paths.
"""

from contextlib import AbstractContextManager
import inspect
from importlib.resources import files, as_file
from pathlib import Path
from typing import Optional, Tuple
from types import ModuleType

from khimera.core.components import Component
from khimera.core.specifications import FieldSpec


class Asset(Component):
    """
    Represents a static resource to provide to the host application.

    Parameters
    ----------
    name : str
        Name of the asset.
    file_path : str
        Path to the resource file, relative to the package root.
    package : str | ModuleType, optional
        Name of the package where the resource is located. It can be either a string representing a
        package name or a module object (e.g., `__name__`).

        Common scenarios:

        - If resources are directly in the package root, use the package name as specified in
          `pyproject.toml` (e.g.  `"my_package"`).
        - If resources are in a subdirectory, use dot notation to specify the subdirectory (e.g.
          `"my_package.resources"`).

        If not provided, the package is inferred from the caller's module where the `Asset`
        instance is created (`__module__` attribute), which is assumed to be the file where the
        plugin is defined.
    description : str, optional
        Human-readable description.

    Notes
    -----
    Resources cannot be loaded directly by resolving their absolute path on the client's filesystem.
    Indeed, during the installation of the plugin, the storage of the package resources depend on
    the packaging tool used (e.g., `setuptools`). The `importlib.resources` module provides a way to
    access the resources in a platform-independent way.

    Examples
    --------
    Consider the following directory structure for the plugin package:

    .. code-block:: none

        my_package/
        ├── __init__.py
        ├── assets/
        │   └── logo.png
        └── plugin.py


    In the plugin specification, add a component for the `logo.png` file in the `assets`
    directory:

    >>> asset = Asset(name="logo", package="my_package", file_path="assets/logo.png")

    In the host application, access the resource file:

    >>> with asset.get_path() as path:
    ...     print(path)
    ...     # Use the path to access the resource file

    See Also
    --------
    importlib.resources
    """

    def __init__(
        self,
        name: str,
        file_path: str,
        package: Optional[str | ModuleType] = None,
        description: Optional[str] = None,
    ):
        super().__init__(name=name, description=description)
        self.file_path = file_path
        self.package = package or self.infer_caller_package(stacklevel=2)

    @classmethod
    def from_caller(
        cls,
        name: str,
        file_path: str,
        description: Optional[str] = None,
        stacklevel: int = 1,
    ) -> "Asset":
        """Build an asset using the caller module as the package anchor."""
        return cls(
            name=name,
            file_path=file_path,
            package=cls.infer_caller_package(stacklevel=stacklevel + 1),
            description=description,
        )

    @staticmethod
    def infer_caller_package(stacklevel: int = 1) -> str:
        """Infer the package anchor from the call site rather than the framework module."""
        frame = inspect.currentframe()
        try:
            for _ in range(stacklevel):
                if frame is None:
                    break
                frame = frame.f_back
            module = inspect.getmodule(frame) if frame is not None else None
            if module is None:
                return __name__
            return module.__name__
        finally:
            del frame

    def get_path(self) -> AbstractContextManager[Path, bool | None]:
        """
        Create a context manager to access the resource file. When used in a `with` statement, it
        provides a `pathlib.Path` object representing the resource.

        Returns
        -------
        Path
            Path to the resource file.

        Notes
        -----
        This implementation ensures that :

        - If the resource is already on the file system, it is accessed directly.
        - If the resource is not on the file system (e.g., in a zip file), it is extracted to a
          temporary location, and the context manager cleans up any temporary files or directories
          after the resource was extracted.
        """
        return as_file(files(self.package).joinpath(self.file_path))


class AssetSpec(FieldSpec[Asset]):
    """
    Declare an asset expected by the host application.

    Parameters
    ----------
    name : str
        Name of the field.
    file_ext : Tuple of str, optional
        Allowed file extensions for the asset, corresponding to file formats that are supported by
        the host application. If not provided, any extension is accepted.
    required : bool, optional
        Whether the field is required.
    unique : bool, optional
        Whether the field admits a single asset. Defaults to ``True``.
    description : str, optional
        Human-readable description.

    Notes
    -----
    By default, assets are not required but they are unique, implying that the host application
    expects a single asset per name.
    """

    COMPONENT_TYPE = Asset

    def __init__(
        self,
        name: str,
        file_ext: Optional[Tuple[str]] = None,
        required: bool = False,
        unique: bool = True,
        description: Optional[str] = None,
    ):
        super().__init__(name=name, required=required, unique=unique, description=description)
        self.file_ext = file_ext

    def validate(self, obj: Asset) -> bool:
        """Check if the asset file extension is allowed."""
        if self.file_ext is None:
            return True
        return obj.file_path.endswith(self.file_ext)
