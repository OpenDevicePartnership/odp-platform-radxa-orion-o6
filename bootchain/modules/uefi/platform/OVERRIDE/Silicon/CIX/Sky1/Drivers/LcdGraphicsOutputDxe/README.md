# LcdGraphicsOutputDxe NULL Pointer Patch

## Summary

`LcdGraphicsOutputDxe.efi` in this directory is the CIX binary-only driver with a **4 byte patch** that removes a
write through a NULL based pointer. The binary is a drop-in replacement for the CIX file with the same name,
`LcdGraphicsOutputDxe.inf` and `LcdGraphicsOutputDxe.depex` are unmodified copies from CIX.

The driver is only needed for the SoC (DPU) GOP. Without this patch, Patina will faults during `LcdGraphicsOutputDxe`
initialization due to the driver attempting to use a pointer to page 0.

## Source

| Item | Value |
| --- | --- |
| Repository | `cix_opensource__release__edk2-non-osi` (`common/cix-edk2-non-osi`) |
| Path | `Silicon/CIX/Sky1/Drivers/LcdGraphicsOutputDxe/LcdGraphicsOutputDxe.efi` |
| Release | `e725a1d` CIX P1 2026Q3 RC2.3 RELEASE |

## The Bug

The driver entry point `LcdGraphicsOutputDxeInitialize` (PE entry `0x3570`) installs its GOP and then calls
`BootServices->LocateProtocol (&gCixCrtcProtocolGuid, NULL, (VOID **) 0x10)`. The third argument, the output
`Interface` pointer, is the constant `0x10`. That looks like the address of a member (offset `0x10`) of a structure
whose base pointer is NULL, rather than a valid destination. `LocateProtocol` therefore writes the CRTC protocol
pointer to address `0x10`.

The same lookup is repeated a few instructions later into the allocated private data (`&Private->Crtc`, offset `0x10`
of the 0x340 byte allocation), so the first call's result is never used. It appears to be a stale line, or a
member access on a structure pointer that was never assigned.

On a standard EDK II DXE Core page 0 is mapped, so the write silently succeeds. Patina has stricter memory protection with page 0 unmapped to catch NULL dereferences.

### Observed Failure

The boot log produces the following exception from the Patina DXE Core with the unpatched RC2.3 driver:

```text
[Patina INFO] Loaded image at 0x000000807f127000 Size=0x8000 EntryPoint=0x807f12a570 LcdGraphicsOutputDxe.efi
[Patina INFO] InstallProtocolInterface: 9042A9DE-23DC-4A38-96FB-7ADED080516A @ 0x000000807a990b78
[Patina INFO] InstallProtocolInterface: 09576E91-6D3F-11D2-8E39-00A0C969723B @ 0x000000807a990b98
[Patina ERROR] EXCEPTION: Synchronous Exception
[Patina ERROR] Page Fault (Data Abort)
[Patina ERROR]  ESR:  0x0000000096000047    ELR:  0x00000007FE3AE5D0   SPSR:  0x0000000020000249    FAR:  0x0000000000000010
[Patina ERROR]   x0:  0x0000000000000004     x1:  0x0000000000000008     x2:  0x000000807A160C10     x3:  0x0000000000000010
[Patina ERROR]   x8:  0x000000807F5C20A8  (the CRTC protocol installed by DpuDxe)
```

`FAR = 0x10` is the faulting address, and `x8` holds the CRTC protocol pointer from `DpuDxe` being stored to it.
The return address in the stack trace, `0x807F12A93C`, minus the image base `0x807F127000` gives `0x393C`, which is
the instruction after the `LocateProtocol` call below.

### Disassembly (unpatched)

`aarch64-none-elf-objdump -D -b binary -m aarch64 LcdGraphicsOutputDxe.efi`. File offsets equal RVAs for this image
(section file alignment equals section alignment, `.text` at `0x1000`).

```text
    3918:  adrp  x0, 0x6000
    391c:  add   x0, x0, #0x24            // &gCixCrtcProtocolGuid (b773037a-76e5-4016-9f60-a304571c7476)
    3920:  str   x0, [sp, #112]
    3924:  mov   x2, #0x10                // <-- Interface = (VOID **) 0x10
    3928:  ldr   x0, [x21, #272]          // gBS
    392c:  mov   x1, #0x0                 // Registration = NULL
    3930:  ldr   x3, [x0, #320]           // gBS->LocateProtocol
    3934:  ldr   x0, [sp, #112]
    3938:  blr   x3
    393c:  mov   x22, x0                  // return address reported in the exception
```

Later, the intended call (`x22` is the private data allocated with `AllocatePool (0x340)`):

```text
    3a00:  add   x2, x22, #0x10           // Interface = &Private->Crtc
    3a04:  mov   x1, #0x0
    3a08:  ldr   x3, [x0, #320]           // gBS->LocateProtocol
    3a0c:  ldr   x0, [sp, #112]           // same gCixCrtcProtocolGuid
    3a10:  blr   x3
```

## The Patch

One instruction at file offset `0x3924` is changed so the unused result is stored in a stack slot instead of at
address `0x10`. `sp + 0xb8` is inside the 192 byte frame, and the only code that reads it (`0x3ca0`, `0x3cd0`) runs
after another `LocateProtocol` call (`0x3ba8`) has overwritten it, so the dummy store is never observed.

| Offset | Before | After | Instruction |
| --- | --- | --- | --- |
| `0x3924` | `02 02 80 d2` | `e2 e3 02 91` | `mov x2, #0x10` &rarr; `add x2, sp, #0xb8` |

Nothing else in the file changes, the PE headers, relocations and checksum fields are untouched (UEFI PE images do
not use the checksum). Verify with:

```bash
cmp -l common/cix-edk2-non-osi/Silicon/CIX/Sky1/Drivers/LcdGraphicsOutputDxe/LcdGraphicsOutputDxe.efi \
      bootchain/modules/uefi/platform/OVERRIDE/Silicon/CIX/Sky1/Drivers/LcdGraphicsOutputDxe/LcdGraphicsOutputDxe.efi
```

which reports exactly four differing bytes at `14629` to `14632` (1-based, offsets `0x3924` to `0x3927`).

## Suggested CIX Fix

In the `LcdGraphicsOutputDxe` source, remove the `LocateProtocol (&gCixCrtcProtocolGuid, ...)` call whose output
argument is not a valid pointer, or pass the intended destination. The call that stores into the private data
structure is the one that is used. Building the driver with a DXE Core that unmaps page 0 (or running it with
Patina) reproduces the fault immediately.
