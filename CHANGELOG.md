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
