# Common

## Overview

This directory contains shared resources consumed by multiple modules of the firmware build. Nothing in this
directory produces a standalone build artifact; instead, it provides source packages, platform data, and tooling
that other components reference at build time.

## Contents

| Path | Description |
| --- | --- |
| `edk2/` | CIX-provided TianoCore EDK II core and BaseTools (submodule) |
| `edk2-platforms/` | EDK II platform and silicon packages for the CIX Sky1 SoC (submodule) |
| `edk2-non-osi/` | EDK II non-open-source / pre-built binary packages (submodule) |
| `spi_flash_config_all.json` | SPI flash layout and partition configuration |
| `tests/` | Shared test suites (e.g., bootchain and ACPI table validation, image validator) |
| `tools/` | Helper scripts (e.g., container entry, GNU toolchain download) |

## Usage

Modules reference this directory through the `ODP_PATH_COMMON` variable defined
in each consuming component's Makefile (currently [`../odp_bootchain/Makefile`](../odp_bootchain/Makefile)). No direct `make` target exists for this directory.
