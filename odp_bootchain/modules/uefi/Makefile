# UEFI firmware build targets for the ODP Platform firmware
#
# SPDX-License-Identifier: MIT
#

# Guard: This makefile must be invoked from the root makefile
ifndef ODP_PATH_TARGET_OUTPUT
$(error This makefile must be invoked from the root makefile)
endif

# Defines specific to this makefile, outputs are separated per build target so debug and release never mix
UEFI_OUT_DIR               := $(ODP_PATH_TARGET_OUTPUT)/uefi
RUST_OUT_DIR               := $(UEFI_OUT_DIR)/Rust
SHELL                      := /bin/bash
export WORKSPACE           := $(CURDIR)
export PACKAGES_PATH       := $(ODP_PATH_COMMON)/edk2:$(CURDIR)/platform:$(ODP_PATH_COMMON)/edk2-platforms:$(ODP_PATH_COMMON)/edk2-non-osi:$(RUST_OUT_DIR)
export GCC5_AARCH64_PREFIX := $(ODP_PATH_GCC5_PREFIX)
export PYTHON_COMMAND      := python3

# The legacy BaseTools parsers require pre-C23 function declaration semantics.
BASETOOLS_FLAGS := BUILD_CC="$(CC) -std=gnu11"
ifeq ($(shell uname -m),aarch64)
BASETOOLS_FLAGS += BUILD_LFLAGS=-no-pie EXTRA_LDFLAGS=-no-pie
endif

# Select matching EDK II and Cargo build profiles.
ifeq ($(ODP_BUILD_TARGET),release)
UEFI_BUILD_TARGET          := RELEASE
PATINA_CARGO_FLAGS         := --release
else
UEFI_BUILD_TARGET          := DEBUG
PATINA_CARGO_FLAGS         :=
endif

# Build Targets
.PHONY: all patch-platform PatinaDxeCore_ru distclean test

all: patch-platform PatinaDxeCore_ru

	$(MAKE) -C $(ODP_PATH_COMMON)/edk2/BaseTools $(BASETOOLS_FLAGS)

	mkdir -p $(UEFI_OUT_DIR)
	m4 -I $(ODP_PATH_COMMON)/edk2-platforms/Platform/CIX/Sky1/Drivers/AcpiSocTables/tool/python3 \
		$(ODP_PATH_O6)/Drivers/AcpiPlatfomTables/RadxaO6Iomux.asl > $(UEFI_OUT_DIR)/Iomux.asl

	. $(ODP_PATH_COMMON)/edk2/edksetup.sh --reconfig && \
	build \
		-a AARCH64 \
		-t GCC5 \
		-p platform/O6.dsc \
		-b $(UEFI_BUILD_TARGET) \
		-D BOARD_NAME=evb \
		-D PATH_BUILD_OUTPUT=$(UEFI_OUT_DIR) \
		-D BUILD_DATE=$$(date +%VM%y%m%d%H%M%SN) \
		-D COMMIT_HASH=$$(git rev-parse --short=12 HEAD) \
		-D SMP_ENABLE=1 \
		-D ACPI_BOOT_ENABLE=1 \
		-D FASTBOOT_LOAD=nvme \
		-D VARIABLE_TYPE=SPI \
		-D STANDARD_MM=TRUE \
		-D SYSTEM_LOADER=common

	mkdir -p $(ODP_PATH_BINS_OUTPUT)
	cp $(UEFI_OUT_DIR)/$(UEFI_BUILD_TARGET)_GCC5/FV/SKY1_BL33_UEFI.fd $(ODP_PATH_BINS_OUTPUT)/

patch-platform:
	@set -euo pipefail; \
	repo_root="$(abspath $(ODP_PATH_BOOTCHAIN)/..)"; \
	submodule_dir="$(ODP_PATH_COMMON)/edk2-platforms"; \
	patch_file="$(CURDIR)/platform/cix-edk2-platforms.patch"; \
	expected_commit=e5cb70f632756654672c66e0c2628d501feffa2c; \
	actual_commit="$$(git -c safe.directory="$$submodule_dir" -C "$$submodule_dir" rev-parse HEAD)"; \
	if [[ "$$actual_commit" != "$$expected_commit" ]]; then \
		echo "error: $$submodule_dir is at commit $$actual_commit, expected commit $$expected_commit." >&2; \
		exit 1; \
	fi; \
	if git -c safe.directory="$$repo_root" -C "$$repo_root" apply --check "$$patch_file" 2>/dev/null; then \
		echo "Applying $$patch_file ..."; \
		git -c safe.directory="$$repo_root" -C "$$repo_root" apply "$$patch_file"; \
	elif git -c safe.directory="$$repo_root" -C "$$repo_root" apply --reverse --check "$$patch_file" 2>/dev/null; then \
		echo "$$patch_file already applied."; \
	else \
		echo "error: $$patch_file does not apply cleanly, check for conflicts." >&2; \
		exit 1; \
	fi

# Build targets for each rust module, will verify formatting and check for warnings as errors
PatinaDxeCore_ru:
	cd platform/Drivers/PatinaDxeCore_ru && cargo fmt -- --check
	cd platform/Drivers/PatinaDxeCore_ru && cargo clippy $(PATINA_CARGO_FLAGS) --target-dir $(RUST_OUT_DIR)/Drivers/PatinaDxeCore_ru -- -D warnings
	cd platform/Drivers/PatinaDxeCore_ru && cargo build $(PATINA_CARGO_FLAGS) --target-dir $(RUST_OUT_DIR)/Drivers/PatinaDxeCore_ru

# Specific clean to remove remnants from tools that don't have a way to put remnants in the Build directory
distclean:
	$(MAKE) -C $(ODP_PATH_COMMON)/edk2/BaseTools clean

# Run unit tests on the host
test:
	cd platform/Drivers/PatinaDxeCore_ru && cargo test \
		--target $$(rustc -vV | sed -n 's/^host: //p') \
		-Z build-std=std,core,alloc,compiler_builtins,test \
		-Z build-std-features=compiler-builtins-mem
