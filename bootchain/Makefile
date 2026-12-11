# Bootchain firmware build for the ODP Platform
#
# SPDX-License-Identifier: MIT
#

SHELL := /bin/bash

# Build target selection applies to source-built UEFI and Patina, not vendor firmware.
target ?= debug
ifneq ($(filter-out debug release,$(target))$(words $(target)),1)
$(error Invalid target '$(target)', valid values are 'debug' or 'release')
endif
export ODP_BUILD_TARGET            := $(target)

# Defines used by this and all child makefiles.
export ODP_PATH_BUILD_OUTPUT       ?= $(CURDIR)/build
export ODP_PATH_TARGET_OUTPUT      := $(ODP_PATH_BUILD_OUTPUT)/$(ODP_BUILD_TARGET)
export ODP_PATH_BINS_OUTPUT        := $(ODP_PATH_TARGET_OUTPUT)/bootchain
export ODP_PATH_BOOTCHAIN          := $(CURDIR)
export ODP_PATH_COMMON             := $(CURDIR)/../common
export ODP_PATH_PACKAGE_TOOL       := $(ODP_PATH_COMMON)/cix-edk2-non-osi/Platform/CIX/Sky1/PackageTool
export ODP_PATH_O6                 := $(ODP_PATH_COMMON)/cix-edk2-platforms/Platform/Radxa/Orion/O6
export ODP_PATH_DOWNLOADS          := $(CURDIR)/downloads
export ODP_PATH_GCC5_PREFIX        := $(ODP_PATH_DOWNLOADS)/gnu-toolchain/bin/aarch64-none-elf-

HOST_ARCH := $(shell uname -m)
ifeq ($(HOST_ARCH),aarch64)
export ODP_PATH_PACKAGE_BINS       := $(ODP_PATH_PACKAGE_TOOL)/AARCH64
else ifeq ($(HOST_ARCH),x86_64)
export ODP_PATH_PACKAGE_BINS       := $(ODP_PATH_PACKAGE_TOOL)/X86_64
else
$(error Unsupported packaging host architecture '$(HOST_ARCH)')
endif

# NOTE:  This key is being provided for signing demonstration only test binaries and should not be used for
# production signing.  Any production signing should use a secure key management process and private keys
# should not be stored in the repository.
export ODP_PATH_OEM_PRIVATE_KEY    := $(ODP_PATH_PACKAGE_TOOL)/Keys/oem_privatekey.pem

# Build targets are all PHONY and rely on the module's makefiles to determine if a build is necessary
.PHONY: all clean distclean test patch-submodules stitch-all pre-built bootloader3 uefi mem_config secure-services

# Prepare the toolchain and firmware inputs before stitching the final image.
all:
	$(ODP_PATH_COMMON)/tools/download-gnu-toolchain.sh
	$(MAKE) pre-built
	$(MAKE) uefi mem_config
	$(MAKE) stitch-all

uefi mem_config secure-services:
	$(MAKE) -C modules/$@ all

# Module's make should not leave any remnant outside the build directory so a normal clean just removes build/
clean:
	rm -rf $(ODP_PATH_BUILD_OUTPUT)

# Distclean is a more thorough clean to target modules that might have things like build tool remnants
distclean: clean
	$(MAKE) -C modules/uefi distclean
	rm -drf $(ODP_PATH_DOWNLOADS)

# A call into each module's test target
test: patch-submodules
	python3 -m unittest discover -s $(ODP_PATH_COMMON)/tests -p 'test_*.py'
	$(MAKE) -C modules/uefi test
	cd $(ODP_PATH_COMMON)/tests/acpi && cargo test

patch-submodules:
	$(MAKE) -C modules/uefi patch-platform

# Bootchain stitch and packaging targets
stitch-all: pre-built bootloader3
	python3 $(ODP_PATH_COMMON)/tests/validate-bootchain.py \
		$(ODP_PATH_COMMON)/spi_flash_config_all.json $(ODP_PATH_BINS_OUTPUT)
	cd $(ODP_PATH_BINS_OUTPUT) && \
	$(ODP_PATH_PACKAGE_BINS)/cix_package_tool \
		-c $(ODP_PATH_COMMON)/spi_flash_config_all.json \
		-o $(ODP_PATH_BINS_OUTPUT)/odp_orion_o6_bootchain.bin
	python3 $(ODP_PATH_COMMON)/tests/validate-bootchain.py \
		$(ODP_PATH_COMMON)/spi_flash_config_all.json $(ODP_PATH_BINS_OUTPUT) \
		--image $(ODP_PATH_BINS_OUTPUT)/odp_orion_o6_bootchain.bin
	cp -f $(ODP_PATH_BINS_OUTPUT)/odp_orion_o6_bootchain.bin \
		$(ODP_PATH_BUILD_OUTPUT)/odp_orion_o6_$(ODP_BUILD_TARGET)_bootchain.bin

pre-built:
	mkdir -p $(ODP_PATH_BINS_OUTPUT)
	cp -f $(ODP_PATH_PACKAGE_TOOL)/Firmwares/bootloader1.img \
		$(ODP_PATH_PACKAGE_TOOL)/Firmwares/bootloader2.img \
		$(ODP_PATH_PACKAGE_TOOL)/Firmwares/se_config.bin \
		$(ODP_PATH_PACKAGE_TOOL)/Firmwares/sfh_fw.bin \
		$(ODP_PATH_PACKAGE_TOOL)/Firmwares/trustzone_config.bin $(ODP_PATH_BINS_OUTPUT)/
	cp -f $(ODP_PATH_O6)/Firmwares/* $(ODP_PATH_BINS_OUTPUT)/
	cp -f $(ODP_PATH_O6)/pm_config/csu_pm_config.bin $(ODP_PATH_BINS_OUTPUT)/
	head -c 8192 /dev/zero | tr '\000' '\377' > $(ODP_PATH_BINS_OUTPUT)/dummy.bin

bootloader3:
	$(ODP_PATH_PACKAGE_BINS)/cix_regen_trusted_key_cert \
		-p $(ODP_PATH_PACKAGE_TOOL)/Keys/oem_publickey.pem \
		-s $(ODP_PATH_OEM_PRIVATE_KEY) \
		-o $(ODP_PATH_BINS_OUTPUT)/trusted_key_no.crt
	$(ODP_PATH_PACKAGE_BINS)/cert_uefi_create_rsa \
		--key-alg rsa \
		--key-size 3072 \
		--hash-alg sha256 \
		-p \
		--ntfw-nvctr 223 \
		--nt-fw-cert $(ODP_PATH_BINS_OUTPUT)/nt_fw_cert.crt \
		--nt-fw-key-cert $(ODP_PATH_BINS_OUTPUT)/nt_fw_key.crt \
		--nt-fw-key $(ODP_PATH_OEM_PRIVATE_KEY) \
		--non-trusted-world-key $(ODP_PATH_OEM_PRIVATE_KEY) \
		--nt-fw $(ODP_PATH_BINS_OUTPUT)/SKY1_BL33_UEFI.fd
	$(ODP_PATH_PACKAGE_BINS)/fiptool create \
		--trusted-key-cert $(ODP_PATH_BINS_OUTPUT)/trusted_key_no.crt \
		--nt-fw-key-cert $(ODP_PATH_BINS_OUTPUT)/nt_fw_key.crt \
		--nt-fw-cert $(ODP_PATH_BINS_OUTPUT)/nt_fw_cert.crt \
		--nt-fw $(ODP_PATH_BINS_OUTPUT)/SKY1_BL33_UEFI.fd \
		$(ODP_PATH_BINS_OUTPUT)/bootloader3.img
