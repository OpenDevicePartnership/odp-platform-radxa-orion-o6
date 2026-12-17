# Secure Services

This directory retains the ODP EC secure-partition sources and their build hook.
They are not part of the default bootchain build: CIX's supplied
`bootloader2.img` does not incorporate these locally built services.

From the [ODP bootchain directory](../../), build explicitly with:

```bash
make secure-services
```

The default Cargo profile is `release`. The module stages
`build/<target>/orion-o6-ec-sp.bin` and `build/<target>/orion-o6-ec-sp.dts`.
These outputs are not consumed by the current signing or stitching targets.

Future integration requires a compatible secure-partition manager, matching
TF-A/TEE sources and packaging, and agreement between the partition DTS,
linker addresses, and secure-world memory layout. Building this module alone
does not integrate it into the flashed firmware.
