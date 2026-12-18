# ODP Platform — Patina Bootchain

This directory is a training module that follow the [Patina DXE core requirements](https://opendevicepartnership.github.io/patina/integrate/patina_dxe_core_requirements.html) to add the Patina Rust DXE core to the unmodified Radxa Orion O6 reference code.  The [odp_bootchain](../odp_bootchain/README.md) project also boots Patina, but includes many other changes that obscure what is needed to enable Patina as a baseline.

## Quick Start

The CIX submodules in [`common`](../common/) use the same layout and names as the [CIX BIOS](https://github.com/cixtech/bios) repository.  To start, get an unmodified CIX build working first by following the CIX instructions, then run these steps from the `common` directory (CIX workspace) in the same environment:

1. Install the latest version of [Rust](https://rust-lang.org/tools/install/).

2. Overlay the modified CIX files on the submodules.  They were created using the files tagged with `CIX P1 2026Q2 RC4 RELEASE` (commit 9212cf39) which should be the current pinned submodules in this repository.

    ```bash
    cp -rv ../patina_bootchain/mods/. ./
    ```

3. Build the Patina DXE core.

    ```bash
    (cd patina_core && cargo build --release)
    ```

4. Rebuild the CIX code.

    ```bash
    ./edk2-non-osi/Platform/CIX/Sky1/PackageTool/build_and_package.sh O6
    ```

## What Changes and Why

The following are the 'what' and 'why' for the changes in the CIX reference code.

### Files: patina_core/*

An Orion O6 specific `main.rs` for the Patina DXE core crates: GIC distributor and redistributor addresses (`0x0E010000`, `0x0E090000`) and a PL011 logger on UART3 (`0x040E0000`).  Patina is pinned to `21.0.3` with a committed `Cargo.lock`.

### File: edk2-non-osi/Silicon/CIX/Sky1/Drivers/LcdGraphicsOutputDxe/LcdGraphicsOutputDxe.efi

This pre-compiled driver was writing to a NULL based address.  Page 0 is mapped by the EDK II core but Patina does not map it to help catch this type of error, so it will cause a boot exception.  The 4 byte fix is used by `odp_bootchain` which has the [full analysis](../odp_bootchain/modules/uefi/platform/OVERRIDE/Silicon/CIX/Sky1/Drivers/LcdGraphicsOutputDxe/README.md) documented.

### File: edk2-platforms/Platform/CIX/Sky1/Library/PlatformLib/ArmPlatformLibMem.c

Patina builds its page tables from the HOB list and needs a cache attribute for every region, which only the version 2 resource descriptor HOB carries.  The file is rewritten to publish a v2 HOB for every region of the memory map without overlaps, as required by the Patina [documentation](https://opendevicepartnership.github.io/patina/integrate/patina_dxe_core_requirements.html).

### File: edk2-platforms/Platform/CIX/Sky1/Sky1Common.fdf.inc

- The DxeMain.inf entry is replaced by a file definition entry to ingest the Rust binary.  The GUID defined must match Patina's `DXE_CORE_ID `(`23C9322F-2AF2-476A-BC4C-26BC88266C71`).
- `CpuDxe` and `ArmGicDxe` are removed because Patina provides both.
- The drivers in the O6 `APRIORI DXE` list are commented out (`APRIORI_OVERRIDE`) and listed first in `O6.fdf` because Patina [does not support a priori dispatch](https://opendevicepartnership.github.io/patina/integrate/patina_dxe_core_requirements.html#12-a-priori-driver-dispatch-is-not-allowed).

### File: edk2-platforms/Platform/Radxa/Platforms/CIX/Sky1/Sky1Common.fdf.inc

Same as Sky1Common.fdf.inc above, removes `PlatformSetupVariableInitDxe` from the shared list.

### File: edk2-platforms/Platform/Radxa/Orion/O6/O6.fdf

The former APRIORI drivers are listed first, in their original order, each with `RuleOverride` to a new rule that uses a TRUE dependency expression instead of building one from the driver's .inf file.  The first pass of the dispatcher discovers them first and loads them in sequence ahead of every other driver.  This is a workaround for this demonstration only, drivers should be updated to provide a valid dependency expression instead.

### File: edk2-platforms/Platform/CIX/Sky1/Patina/True.depex

New file, the two byte dependency expression `TRUE` (`0x06`) `END` (`0x08`) used by the rules in O6.fdf.

### File: edk2-platforms/Silicon/CIX/Sky1/Drivers/NorFlashStmmRuntimeDxe/NorFlashStmmRuntimeDxe.c

The `AddMemorySpace` call for the flash is removed due to it already being declared by the HOBs.
