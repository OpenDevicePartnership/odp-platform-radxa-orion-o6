# UEFI Firmware

## Overview

This module builds the UEFI firmware (BL33) for the Radxa Orion O6 platform,
based on the TianoCore EDK II framework. The resulting firmware image provides
platform initialization, ACPI tables, driver dispatch, and boot services for the
CIX Sky1 SoC.

## Source

| Directory | Description |
| --- | --- |
| `platform/` | Platform-specific DSC, FDF, drivers, and Rust modules |

The TianoCore EDK II core and BaseTools are shared in
[`../../../common/edk2/`](../../../common/edk2/). Additional platform packages
are shared in `common/edk2-platforms` and `common/edk2-non-osi`,
relative to the repository root.

## Build

This module is built as part of the ODP bootchain `make all` target. It can
also be built directly from the `odp_bootchain/` directory:

```bash
make uefi
```

### Key Build Parameters

| Parameter | Value |
| --- | --- |
| Architecture | AArch64 |
| Toolchain | GCC5 |
| Build Type | `target=debug`: DEBUG; `target=release`: RELEASE |
| Debug Output | `target=debug`: enabled; `target=release`: EDK II `DEBUG()` and `ASSERT()` compiled out via `MDEPKG_NDEBUG`, Patina logging compiled out via `log/release_max_level_off` |
| Serial Console | Platform UART library retained for both build targets |
| Platform DSC | `platform/O6.dsc` |
| Variable Store | SPI flash |
| Secure MM | StandaloneMM (via OP-TEE) |
| TPM | Disabled, matching the CIX reference defaults |

### Rust Components

The build includes Rust-based DXE drivers (e.g., `PatinaDxeCore_ru`). Rust code
is checked for formatting (`cargo fmt`) and warnings-as-errors (`cargo clippy`)
before compilation.
Debug builds use Cargo's dev profile; release builds use `--release` with size
optimization and debug symbols retained. The firmware packages the matching
profile's DXE Core binary.

## Additional Targets

| Target | Description |
| --- | --- |
| `make test` | Run Rust unit tests on the host |
| `distclean` | Clean EDK II BaseTools build artifacts |

## Output

| Artifact | Description |
| --- | --- |
| `SKY1_BL33_UEFI.fd` | UEFI firmware flash image |

The output binary is placed in the final bootchain binaries directory for
inclusion in the stitched firmware image.
