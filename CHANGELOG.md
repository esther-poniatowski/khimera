# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- `-v`/`--version` prints the version without a command. The option was not eager, so the command
  line stopped with "Missing command" and status 2.
- `PluginValidator.validate` reports a field that the model does not declare as unknown, instead of
  stopping with an `AttributeError`.
- `PluginValidator.extract` keeps the first component of a field that admits a single one, instead
  of stopping with a `TypeError`.
- `TypeConstrainedDict` reads any mapping, in `update` and at its creation. It iterated over the keys
  of a mapping other than a `dict`, and stopped with a `ValueError`.
- `TypeConstrainedList`, `TypeConstrainedDict` and `ComponentSet` store the items of a generator. The
  type check consumed it: the items were lost, and a slice assignment deleted the slice.
- `PluginValidator.extract` removes a field that is both invalid and not unique, instead of stopping
  with a `KeyError`.
- `PluginRegistry.get` takes its argument `name` as optional, as documented.
- **Breaking:** `PluginRegistry.get` and `PluginFinder.filter` return a new list in every case, as annotated.
  Without a filter, they returned the internal container, so a change of the result changed the
  registry or the finder.
