//! Patina DXE Core for the Radxa Orion O6 (CIX Sky1)
//!
//! This is the entire platform-specific part of Patina: where the debug UART and GIC live and which components the
//! core dispatches.  Everything else comes from the `patina_dxe_core` crate.
//!
//! SPDX-License-Identifier: MIT
//!

#![cfg(target_os = "uefi")]
#![no_std]
#![no_main]

use core::{ffi::c_void, fmt::Write, panic::PanicInfo};
use patina::serial::uart::UartPl011;
use patina_dxe_core::*;
use patina_ffs_extractors::CompositeSectionExtractor;

// Values below come from the CIX reference code in common/edk2-platforms.

/// Debug UART (UART3, 40 pin header).  Matches `PcdSerialRegisterBase` when `DEBUG_ON_UART3` is TRUE in the O6 build,
/// so Patina and EDK II share a serial console.  The port is already initialized by the time Patina starts.
const UART_BASE: usize = 0x040E_0000;

/// GIC distributor base, `PcdGicDistributorBase`.
const GICD_BASE: u64 = 0x0e01_0000;

/// GIC redistributor base, `PcdGicRedistributorsBase`.
const GICR_BASE: u64 = 0x0e09_0000;

//
// Panic handler and logger
//

#[panic_handler]
fn panic(info: &PanicInfo) -> ! {
    log::error!("{}", info);
    loop {}
}

struct UartWriter<'a>(&'a UartPl011);

impl Write for UartWriter<'_> {
    fn write_str(&mut self, s: &str) -> core::fmt::Result {
        s.bytes().for_each(|byte| self.0.write_byte(byte));
        Ok(())
    }
}

struct UartLogger {
    uart: UartPl011,
}

impl log::Log for UartLogger {
    fn enabled(&self, _metadata: &log::Metadata) -> bool {
        true
    }

    fn log(&self, record: &log::Record) {
        let _ = write!(UartWriter(&self.uart), "[Patina {}] {}\r\n", record.level(), record.args());
    }

    fn flush(&self) {}
}

static LOGGER: UartLogger = UartLogger { uart: UartPl011::new(UART_BASE) };

//
// Platform configuration
//

struct OrionO6;

impl MemoryInfo for OrionO6 {}

impl CpuInfo for OrionO6 {
    fn gic_bases() -> GicBases {
        // SAFETY: These are the GIC addresses of the Sky1 SoC.
        unsafe { GicBases::new(GICD_BASE, GICR_BASE) }
    }
}

impl ComponentInfo for OrionO6 {}

impl PlatformInfo for OrionO6 {
    type CpuInfo = Self;
    type MemoryInfo = Self;
    type ComponentInfo = Self;
    type Extractor = CompositeSectionExtractor;
}

static CORE: Core<OrionO6> = Core::new(CompositeSectionExtractor::new());

//
// Entry point, the DXE IPL jumps here with the HOB list
//

#[cfg_attr(target_os = "uefi", unsafe(export_name = "efi_main"))]
pub extern "efiapi" fn _start(physical_hob_list: *const c_void) -> ! {
    // Ignore errors since there is nowhere to report them
    let _ = log::set_logger(&LOGGER).map(|()| log::set_max_level(log::LevelFilter::Info));
    log::info!("Patina DXE Core entry");

    CORE.entry_point(physical_hob_list);
}
