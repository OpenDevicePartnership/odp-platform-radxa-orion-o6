/*
 * Copyright 2026 - Cix Technology Group Co., Ltd. All Rights Reserved.
 *
 */

#include <Include/AcpiScmi.h>

External (UDBG, MethodObj)

// Skin temperature sensor
Device (TMPT)
{
  Name (_HID, "MSFT000A")
  Name (_UID, 0)
  Name (_STA, 0xF)

  Name (TCUR, 0x0) // Current temperature
  Name (TMIN, 0x0) // Minimum temperature threshold
  Name (TMAX, 0x0) // Maximum temperature threshold

  Method (_TMP, 0, Serialized)
  {
    Name (BUF0, Buffer (9)
    {
      0xDA, 0x03, 0xB3, 0x3E, 0x0C, 0x00, 0x00, 0x00, 0x00
    })
    Name (BUF1, Buffer (12) {})

    If (\_SB.EC0.TRAS (BUF0, SizeOf (BUF0), BUF1, SizeOf (BUF1)) == 0)
    {
      CreateByteField (BUF1, 0x0A, TMPI) // Integral part of temperature
      CreateByteField (BUF1, 0x0B, TMPF) // Fractional part, in hundredths of a degree
      TMPI = ToInteger (TMPI)
      TMPF = ToInteger (TMPF)

      // Convert to tenths of a kelvin.
      Multiply (TMPI, 10, Local0)
      Divide (TMPF, 10, , Local1)
      Add (Local0, Local1, Local0)
      Add (Local0, 2732, Local0)
      Store (Local0, TCUR)
      Return (Local0)
    }

    Return (Zero)
  }

  // Arg0 GUID
  //      1f0849fc-a845-4fcf-865c-4101bf8e8d79 - Temperature GUID
  // Arg1 Revision
  // Arg2 Function Index
  // Arg3 Function dependent
  Method (_DSM, 0x4, Serialized)
  {
    If (LEqual (ToUUID ("1f0849fc-a845-4fcf-865c-4101bf8e8d79"), Arg0))
    {
      Switch (Arg2)
      {
        Case (0)
        {
          // Functions 0 and 1 are supported.
          Return (Buffer () {0x03, 0x00, 0x00, 0x00})
        }

        // Update thresholds.
        // Arg3 = Package () { LowTemp, HighTemp }
        Case (1)
        {
          TMIN = DeRefOf (Index (Arg3, 0))
          TMAX = DeRefOf (Index (Arg3, 1))

          Return (Buffer () {0x00, 0x00, 0x00, 0x00})
        }
      }
    }

    Return (Ones)
  }
}

// Microsoft customized I/O driver
Device (CIO1)
{
  Name (_HID, "MSFT000B")
  Name (_UID, 0)
  Name (_STA, 0xF)

  // Arg0 GUID
  //      07ff6382-e29a-47c9-ac87-e79dad71dd82 - Input
  //      d9b9b7f3-2a3e-4064-8841-cb13d317669e - Output
  // Arg1 Revision
  // Arg2 Function Index
  // Arg3 Function dependent
  Method (_DSM, 0x4, Serialized)
  {
    // Input variable
    If (LEqual (ToUUID ("07ff6382-e29a-47c9-ac87-e79dad71dd82"), Arg0))
    {
      Switch (Arg2)
      {
        Case (0)
        {
          Return (Buffer () {0x00, 0x00, 0x00, 0x00})
        }
      }

      Return (Ones)
    }

    // 0: success
    // 1: Failure, invalid parameter
    // 2: Failure, unsupported version
    // 3: Failure, hardware error
    // Output variable: OS -> platform
    If (LEqual (ToUUID ("d9b9b7f3-2a3e-4064-8841-cb13d317669e"), Arg0))
    {
      Switch (Arg2)
      {
        Case (0)
        {
          Return (Buffer () {0x00, 0x00, 0x00, 0x00})
        }
      }

      Return (Ones)
    }

    Return (Ones)
  }
}

// MPTF core driver
Device (MPCT)
{
  Name (_HID, "MSFT000D")
  Name (_UID, 0)
  Name (_STA, 0xF)
}

// MPTF thermal policy client
ThermalZone (TPOL)
{
  Name (_HID, "MSFT000E")
  Name (_UID, 0x0)
  Name (_STA, 0xF)

  Method (_DSM, 0x4, Serialized)
  {
    If (LEqual (ToUUID ("DE3180F9-CFBD-4FE8-BD22-711DEFF93DFC"), Arg0))
    {
      Switch (Arg2)
      {
        Case (0)
        {
          Return (Buffer () {0x03, 0x00, 0x00, 0x00})
        }

        Case (1)
        {
          // Arg3 is status from the thermal policy client driver.
          Return (Zero)
        }
      }
    }

    Return (Ones)
  }
}

// MPTF power limit client driver
Device (PLCD)
{
  Name (_HID, "MSFT000F")
  Name (_UID, 0x0)
  Name (_STA, 0xF)
}

// MPTF power source client
Device (MPSC)
{
  Name (_HID, "MSFT0010")
  Name (_UID, 0)
  Name (_STA, 0xF)
}

// MPTF signal I/O client driver
Device (MPSI)
{
  Name (_HID, "MSFT0011")
  Name (_UID, 0)
  Name (_STA, 0xF)
}

Device (SOC0)
{
  Name (_HID, "CIXHA037")
  Name (_UID, 0)
  Name (_STA, 0xF)
}

// MPTF power tracker
Device (MTPT)
{
  Name (_HID, "MSFT0012")
  Name (_UID, 0)
  Name (_STA, 0xF)
}
