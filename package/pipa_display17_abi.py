# Generated from ref-j716f/scripts/build-j716f-display-keystore.py (21H461 arm64 ABI).
from __future__ import annotations
import hashlib
import struct
from pathlib import Path

PRELINK_SLIDE = 0x1000000
LEGACY_VTABLE_LEN = 358
EXPECTED_PURE_SLOTS = [211, 213, 245, 246, 306, 307, 337, 338, 345]
EXPECTED_OWNED_SLOTS = sorted(
    [0, 1, 7, 14, 84, 86, 87, 141, 155, 184, 188, 288, 290, 296, 301] + EXPECTED_PURE_SLOTS
)

def audit_kernelcache(kc_path: Path) -> tuple[int, list[int], list[int], dict[str, int]]:
    blob = kc_path.read_bytes()
    img = macho(blob)

    def read_slid(va_slid: int, size: int) -> bytes:
        at = backed_offset(img['segments'], va_slid + PRELINK_SLIDE, size, len(blob))
        require(at is not None, f'unbacked kernelcache VA {va_slid:#x} (+slide)')
        return blob[at : at + size]

    def vptr_from_ctor(pc_slid: int) -> int:
        a, b, c = struct.unpack('<3I', read_slid(pc_slid, 12))
        require(
            (a & 0x9F00001F) == 0x90000008 and (b & 0xFFC003FF) == 0x91000108 and c == 0x91004108,
            f'unexpected constructor ADRP/ADD/vptr header at {pc_slid:#x}',
        )
        imm = ((a >> 5) & 0x7FFFF) * 4 + ((a >> 29) & 3)
        if imm & (1 << 20):
            imm -= 1 << 21
        pc_unslid = pc_slid + PRELINK_SLIDE
        vptr_unslid = (pc_unslid & ~4095) + (imm << 12) + ((b >> 10) & 4095) + 16
        return vptr_unslid - PRELINK_SLIDE

    def branch_target(pc_slid: int) -> int:
        w = struct.unpack('<I', read_slid(pc_slid, 4))[0]
        require((w & 0xFC000000) == 0x94000000, f'expected direct BL at {pc_slid:#x}')
        imm = w & 0x3FFFFFF
        if imm & (1 << 25):
            imm -= 1 << 26
        return pc_slid + 4 * imm

    # Verify IOMobileFramebufferLegacy -> Service -> Framebuffer constructor chain
    base_vptr = vptr_from_ctor(0xFFFFFFF00577B324)
    service_vptr = vptr_from_ctor(0xFFFFFFF00577B51C)
    legacy_vptr = vptr_from_ctor(0xFFFFFFF0057865D8)
    require(
        branch_target(0xFFFFFFF0057865FC) == 0xFFFFFFF00577B510
        and branch_target(0xFFFFFFF00577B540) == 0xFFFFFFF00577B318
        and branch_target(0xFFFFFFF005786630) == 0xFFFFFFF00577B55C,
        'original Legacy -> Service -> Framebuffer constructor/destructor chain mismatch',
    )

    base_vt = struct.unpack('<262Q', read_slid(base_vptr, 262 * 8))
    service_vt = struct.unpack('<262Q', read_slid(service_vptr, 262 * 8))
    require(
        [i for i, (a, b) in enumerate(zip(base_vt, service_vt)) if a != b] == [0, 1, 7],
        'IOMobileFramebufferService overrides unexpected slots',
    )

    legacy_vt_unslid = struct.unpack(f'<{LEGACY_VTABLE_LEN}Q', read_slid(legacy_vptr, LEGACY_VTABLE_LEN * 8))
    require(
        all(legacy_vt_unslid) and read_slid(legacy_vptr + LEGACY_VTABLE_LEN * 8, 24) == bytes(24),
        'unexpected IOMobileFramebufferLegacy vtable extent or boundary',
    )
    pure_target = legacy_vt_unslid[EXPECTED_PURE_SLOTS[0]]
    pure = [i for i, va in enumerate(legacy_vt_unslid) if va == pure_target]
    require(pure == EXPECTED_PURE_SLOTS, f'unexpected abstract slots: {pure}')

    # Slide every IOMobileGraphicsFamily slot by -PRELINK_SLIDE
    legacy_vt_slid = [va - PRELINK_SLIDE for va in legacy_vt_unslid]

    # Verify key original methods and instruction signatures
    require(
        read_slid(0xFFFFFFF005787EF8, 16) == bytes.fromhex('080040f9088144f900013fd6e0000037'),
        'startHardware() call/check mismatch',
    )
    getter = legacy_vt_slid[249]
    for off, field in [(0x30, 5808), (0x58, 5812)]:
        insn = struct.unpack('<I', read_slid(getter + off, 4))[0]
        require(insn == (0xB9400000 | ((field // 4) << 10) | (8 << 5) | 8), 'width/height getter field mismatch')
    require(
        legacy_vt_slid[295] == 0xFFFFFFF005795B88
        and read_slid(0xFFFFFFF005795B98, 16) == bytes.fromhex('e00740f9280080520101001272d3ff97'),
        'completeCurrentSwap() slot 295 mismatch',
    )
    require(
        read_slid(0xFFFFFFF00578AA7C, 24)
        == bytes.fromhex('080040f9084545f9030080d2e20303aa0400805200013fd6'),
        'collectCompletionReports() call mismatch',
    )
    require(
        read_slid(0xFFFFFFF005777E9C, 16) == bytes.fromhex('080040f908e142f900013fd6c0000036'),
        'isMainDisplay() dispatch mismatch',
    )
    require(
        read_slid(0xFFFFFFF005796720, 16) == bytes.fromhex('ff0302d1fd7b07a9fdc30191a0831ff8')
        and read_slid(0xFFFFFFF005796830, 4) == bytes.fromhex('08ed4af9')
        and read_slid(0xFFFFFFF00579685C, 16) == bytes.fromhex('e2230091c3008052240080521684ff97')
        and read_slid(0xFFFFFFF005795FBC, 4) == bytes.fromhex('0ab182d2'),
        'original vsync notify sender mismatch',
    )
    require(
        legacy_vt_slid[301] == 0xFFFFFFF00579EA5C
        and read_slid(0xFFFFFFF00579EA68, 8) == bytes.fromhex('888888d28888a0f2')
        and read_slid(0xFFFFFFF00579EC54, 4) == bytes.fromhex('08b544f9'),
        'slot 301 refresh words mismatch',
    )
    require(
        read_slid(0xFFFFFFF00579EBB8, 16) == bytes.fromhex('ff0302d1fd7b07a9fdc30191a0031ff8')
        and read_slid(0xFFFFFFF00579ED54, 16) == bytes.fromhex('086540f90173ff90218c0c9100013fd6'),
        'setDisplayRefreshProperties mismatch',
    )

    fixed_bindings: dict[str, int] = {
        '__ZN25IOMobileFramebufferLegacyC2EPK11OSMetaClass': 0xFFFFFFF0057865CC,
        '__ZN25IOMobileFramebufferLegacyD2Ev': 0xFFFFFFF005786618,
        '__ZN25IOMobileFramebufferLegacy10gMetaClassE': 0xFFFFFFF006B35940,
        '__ZTV25IOMobileFramebufferLegacy': legacy_vptr - 16,
        '_native_legacy_vsync_notify': 0xFFFFFFF005796720,
        '_native_legacy_set_refresh_properties': 0xFFFFFFF00579EBB8,
    }

    for name, address, field, wide in [
        ('descriptor', 0xFFFFFFF004B9EAD0, 48, True),
        ('width', 0xFFFFFFF004B9EBBC, 88, True),
        ('height', 0xFFFFFFF004B9EBC4, 96, True),
        ('stride', 0xFFFFFFF004B9EBD4, 104, True),
        ('allocation', 0xFFFFFFF004B9EBFC, 144, True),
        ('format', 0xFFFFFFF004B9EBAC, 128, False),
        ('planes', 0xFFFFFFF004B9EBF4, 152, False),
    ]:
        expected = (0xF9400000 if wide else 0xB9400000) | ((field // (8 if wide else 4)) << 10)
        require(
            read_slid(address, 8) == struct.pack('<2I', expected, 0xD65F03C0),
            f'original IOSurface getter {name} mismatch at {address:#x}',
        )
        fixed_bindings['_native_legacy_surface_' + name] = address

    return legacy_vptr, legacy_vt_slid, pure, fixed_bindings



def write_abi_header(pure: list[int]) -> Path:
    lines = [
        '// SPDX-License-Identifier: BSD-2-Clause-Patent',
        '// Generated from 21H461 IOMobileFramebufferLegacy vtable audit.',
        '#pragma once',
        '#include <IOKit/IOService.h>',
        '#include <libkern/libkern.h>',
        'struct OriginalLegacySwapRequest;',
        'struct OriginalLegacyStateRequest { uint32_t skipRequested, requested, skipPowered, powered; uint8_t changed; uint8_t pad[11]; };',
        'static constexpr unsigned kLegacyVsyncClients = 5592;',
        'static constexpr unsigned kRequestRect0 = 17, kRequestRect1 = 81, kRequestMasks = 792, kRequestOptions = 804, kRequestDims = 816, kRequestSurfaces = 2624, kRequestNext = 2960;',
        '#define NATIVE_LEGACY_LEAVES(LEAF) LEAF(211) LEAF(245) LEAF(246) LEAF(306) LEAF(307) LEAF(338) LEAF(345)',
        'class IOMobileFramebufferLegacy : public IOService {',
        ' OSDeclareAbstractStructors(IOMobileFramebufferLegacy)',
        ' unsigned char originalPrivate[0x18a0 - sizeof(IOService)];',
        'public:',
        ' void installBootDimensions(uint32_t width, uint32_t height) {',
        '  *reinterpret_cast<uint32_t *>(reinterpret_cast<unsigned char *>(this) + 5808) = width;',
        '  *reinterpret_cast<uint32_t *>(reinterpret_cast<unsigned char *>(this) + 5812) = height;',
        ' }',
        ' const OriginalLegacySwapRequest *pendingSwapRequest() const {',
        '  const OriginalLegacySwapRequest *request = nullptr;',
        '  memcpy(&request, reinterpret_cast<const unsigned char *>(this) + 5480, sizeof(request));',
        '  return request;',
        ' }',
        ' const OriginalLegacySwapRequest *queuedAfter(const OriginalLegacySwapRequest *request) const {',
        '  if (!request) return nullptr;',
        '  const OriginalLegacySwapRequest *next = nullptr;',
        '  memcpy(&next, reinterpret_cast<const unsigned char *>(request) + kRequestNext, sizeof(next));',
        '  return next;',
        ' }',
        ' bool activateOnlyPendingSwap(const OriginalLegacySwapRequest *request) {',
        '  auto self = reinterpret_cast<unsigned char *>(this);',
        '  auto bytes = reinterpret_cast<const unsigned char *>(request);',
        '  const void *current = nullptr, *head = nullptr, *tail = nullptr, *next = nullptr, *previous = nullptr;',
        '  memcpy(&current, self + 5472, 8); memcpy(&head, self + 5480, 8); memcpy(&tail, self + 5488, 8);',
        '  if (!request || current || head != request) return false;',
        '  memcpy(&next, bytes + 2960, 8); memcpy(&previous, bytes + 2968, 8);',
        '  if (previous != self + 5480) return false;',
        '  if (next) {',
        '   const void *link = self + 5480;',
        '   memcpy(const_cast<unsigned char *>(reinterpret_cast<const unsigned char *>(next)) + 2968, &link, 8);',
        '  } else if (tail != bytes + 2960) return false;',
        '  memcpy(self + 5472, &request, 8);',
        '  if (next) { memcpy(self + 5480, &next, 8); }',
        '  else { const void *empty = nullptr, *emptyTail = self + 5480; memcpy(self + 5480, &empty, 8); memcpy(self + 5488, &emptyTail, 8); }',
        '  return true;',
        ' }',
        ' void free() override;',
        ' bool init(OSDictionary *properties = nullptr) override;',
        ' IOReturn setProperties(OSObject *) override;',
        ' void systemWillShutdown(IOOptionBits) override;',
        ' IOService *probe(IOService *, SInt32 *) override;',
        ' bool start(IOService *) override;',
        ' void stop(IOService *) override;',
        ' IOWorkLoop *getWorkLoop() const override;',
        ' IOReturn newUserClient(task_t, void *, UInt32, IOUserClient **) override;',
        ' IOReturn setPowerState(unsigned long, IOService *) override;',
    ]
    for i in range(168, LEGACY_VTABLE_LEN):
        if i == 184:
            lines.append(' virtual bool isMainDisplay();')
        elif i == 188:
            lines.append(' virtual IOReturn getDotPitch(uint32_t *);')
        elif i == 213:
            lines.append(' virtual IOReturn supportedFrameInfo(uint32_t, uint32_t *, char *, uint32_t *) = 0;')
        elif i == 249:
            lines.append(' virtual void getDisplayDimensions(uint32_t *, uint32_t *);')
        elif i == 288:
            lines.append(' virtual bool startHardware();')
        elif i == 290:
            lines.append(' virtual void kickSwapQueue();')
        elif i == 295:
            lines.append(' virtual void completeCurrentSwap();')
        elif i == 296:
            lines.append(' virtual bool validateSwap(const OriginalLegacySwapRequest *);')
        elif i == 301:
            lines.append(' virtual bool getRefreshAttributes(uint64_t *, bool);')
        elif i == 337:
            lines.append(' virtual IOReturn collectCompletionReports(uint32_t, void *, uint32_t *, uint32_t) = 0;')
        elif i == 354:
            lines.append(' virtual int applyStateRequest(OriginalLegacyStateRequest *, bool);')
        elif i in pure:
            lines.append(f' virtual __attribute__((noreturn)) void opaque{i}() = 0;')
        else:
            lines.append(f' virtual __attribute__((deprecated("Unclassified ABI"))) void opaque{i}();')
    lines.append('};')
    lines.append('static_assert(sizeof(IOMobileFramebufferLegacy) == 0x18a0, "Actual original instance extent");')
    header = Path(OUT) / 'OriginalLegacyFramebufferABI.h'
    header.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return header




HID_VTABLE_LEN = 207
EXPECTED_HID_PURE_SLOTS = [180]
EXPECTED_HID_OWNED_SLOTS = [0, 1, 7, 14, 86, 87, 111, 171, 173, 180]

def audit_hid_kernelcache(kc_path: Path) -> tuple[int, list[int], dict[str, int]]:
    blob = kc_path.read_bytes()
    img = macho(blob)

    def read_slid(va_slid: int, size: int) -> bytes:
        at = backed_offset(img['segments'], va_slid + PRELINK_SLIDE, size, len(blob))
        require(at is not None, f'unbacked HID kernelcache VA {va_slid:#x} (+slide)')
        return blob[at : at + size]

    hid_vptr = 0xFFFFFFF005D045C0
    hid_vt_unslid = struct.unpack(f'<{HID_VTABLE_LEN}Q', read_slid(hid_vptr, HID_VTABLE_LEN * 8))
    require(
        all(hid_vt_unslid) and read_slid(hid_vptr + HID_VTABLE_LEN * 8, 24) == bytes(24),
        'unexpected IOHIDDevice vtable extent or boundary',
    )
    pure_target = hid_vt_unslid[EXPECTED_HID_PURE_SLOTS[0]]
    pure = [i for i, va in enumerate(hid_vt_unslid) if va == pure_target]
    require(pure == EXPECTED_HID_PURE_SLOTS, f'unexpected IOHIDDevice abstract slots: {pure}')

    hid_vt_slid = [va - PRELINK_SLIDE for va in hid_vt_unslid]
    require(
        read_slid(0xFFFFFFF004AD94F8, 0x20)
        == bytes.fromhex('fd7bbfa9fd0300912bd90094489100f008011791080000f9fd7bc1a8c0035fd6'),
        'IOHIDDevice C2 constructor / vptr store mismatch',
    )
    require(
        read_slid(0xFFFFFFF004AD9AEC, 0x34)
        == bytes.fromhex(
            '680240f908a142f9e00313aae10314aa00013fd6680240f9603d003608d142f9e1630091e00313aa00013fd6a02d0035e00f40f9'
        ),
        'IOHIDDevice handleStart / report-descriptor ABI mismatch',
    )
    require(
        hid_vt_slid[181] == 0xFFFFFFF004ADD0C4
        and read_slid(0xFFFFFFF004ADD110, 28)
        == bytes.fromhex('680240f9081543f9e00313aae20316aae30315aae40314aa00013fd6'),
        'IOHIDDevice handleReport ABI mismatch',
    )

    fixed_bindings: dict[str, int] = {
        '__ZN11IOHIDDeviceC2EPK11OSMetaClass': 0xFFFFFFF004AD94F8,
        '__ZN11IOHIDDeviceD2Ev': 0xFFFFFFF004AD9518,
        '__ZN11IOHIDDevice10gMetaClassE': 0xFFFFFFF006AE6FA0,
        '__ZTV11IOHIDDevice': hid_vptr - 16,
    }
    return hid_vptr, hid_vt_slid, fixed_bindings


def write_hid_abi_header() -> Path:
    lines = [
        '// SPDX-License-Identifier: BSD-2-Clause-Patent',
        '// Generated from 21H461 IOHIDDevice vtable audit.',
        '#pragma once',
        '#include <IOKit/IOService.h>',
        '#include <IOKit/IOMemoryDescriptor.h>',
        'class IOHIDDevice : public IOService {',
        ' OSDeclareAbstractStructors(IOHIDDevice)',
        ' unsigned char originalPrivate[0xd0 - sizeof(IOService)];',
        'public:',
        ' using IOService::setProperty;',
        ' IOReturn Dispatch(IORPC) override;',
        ' void free() override;',
        ' bool init(OSDictionary *properties = nullptr) override;',
        ' bool setProperty(const OSSymbol *, OSObject *) override;',
        ' bool willTerminate(IOService *, IOOptionBits) override;',
        ' IOReturn configureReport(IOReportChannelList *, IOReportConfigureAction, void *, void *) override;',
        ' IOReturn updateReport(IOReportChannelList *, IOReportUpdateAction, void *, void *) override;',
        ' bool start(IOService *) override;',
        ' void stop(IOService *) override;',
        ' bool handleOpen(IOService *, IOOptionBits, void *) override;',
        ' void handleClose(IOService *, IOOptionBits) override;',
        ' bool handleIsOpen(const IOService *) const override;',
        ' bool matchPropertyTable(OSDictionary *, SInt32 *) override;',
        ' IOReturn message(UInt32, IOService *, void *) override;',
        ' IOReturn newUserClient(task_t, void *, UInt32, OSDictionary *, IOUserClient **) override;',
    ]
    for i in range(168, HID_VTABLE_LEN):
        if i == 171:
            lines.append(' virtual OSString *newTransportString() const;')
        elif i == 173:
            lines.append(' virtual OSString *newProductString() const;')
        elif i == 180:
            lines.append(' virtual IOReturn newReportDescriptor(IOMemoryDescriptor **) const = 0;')
        elif i == 181:
            lines.append(' virtual IOReturn handleReport(IOMemoryDescriptor *, unsigned, IOOptionBits);')
        else:
            lines.append(
                f' virtual __attribute__((deprecated("Unqualified prototype: never call from source"))) void opaque{i}();'
            )
    lines.append('};')
    lines.append('static_assert(sizeof(IOHIDDevice) == 0xd0, "Original device instance size");')
    header = OUT / 'OriginalHidDeviceABI.h'
    header.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return header



def write_hid_abi_header() -> Path:
    lines = [
        '// SPDX-License-Identifier: BSD-2-Clause-Patent',
        '// Generated from 21H461 IOHIDDevice vtable audit.',
        '#pragma once',
        '#include <IOKit/IOService.h>',
        '#include <IOKit/IOMemoryDescriptor.h>',
        'class IOHIDDevice : public IOService {',
        ' OSDeclareAbstractStructors(IOHIDDevice)',
        ' unsigned char originalPrivate[0xd0 - sizeof(IOService)];',
        'public:',
        ' using IOService::setProperty;',
        ' IOReturn Dispatch(IORPC) override;',
        ' void free() override;',
        ' bool init(OSDictionary *properties = nullptr) override;',
        ' bool setProperty(const OSSymbol *, OSObject *) override;',
        ' bool willTerminate(IOService *, IOOptionBits) override;',
        ' IOReturn configureReport(IOReportChannelList *, IOReportConfigureAction, void *, void *) override;',
        ' IOReturn updateReport(IOReportChannelList *, IOReportUpdateAction, void *, void *) override;',
        ' bool start(IOService *) override;',
        ' void stop(IOService *) override;',
        ' bool handleOpen(IOService *, IOOptionBits, void *) override;',
        ' void handleClose(IOService *, IOOptionBits) override;',
        ' bool handleIsOpen(const IOService *) const override;',
        ' bool matchPropertyTable(OSDictionary *, SInt32 *) override;',
        ' IOReturn message(UInt32, IOService *, void *) override;',
        ' IOReturn newUserClient(task_t, void *, UInt32, OSDictionary *, IOUserClient **) override;',
    ]
    for i in range(168, HID_VTABLE_LEN):
        if i == 171:
            lines.append(' virtual OSString *newTransportString() const;')
        elif i == 173:
            lines.append(' virtual OSString *newProductString() const;')
        elif i == 180:
            lines.append(' virtual IOReturn newReportDescriptor(IOMemoryDescriptor **) const = 0;')
        elif i == 181:
            lines.append(' virtual IOReturn handleReport(IOMemoryDescriptor *, unsigned, IOOptionBits);')
        else:
            lines.append(
                f' virtual __attribute__((deprecated("Unqualified prototype: never call from source"))) void opaque{i}();'
            )
    lines.append('};')
    lines.append('static_assert(sizeof(IOHIDDevice) == 0xd0, "Original device instance size");')
    header = Path(OUT) / 'OriginalHidDeviceABI.h'
    header.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return header


def audit_usb_xdci_kernelcache(kc_path: Path) -> tuple[int, list[int], dict[str, int]]:
    """Verify exact 21H461 AppleUSBXDCI ABI (0x2440 bytes, 267 vtable slots, 7 pure slots)."""
    blob = kc_path.read_bytes()
    img = macho(blob)

    def read_slid(va_slid: int, size: int) -> bytes:
        at = backed_offset(img['segments'], va_slid + PRELINK_SLIDE, size, len(blob))
        require(at is not None, f'unbacked AppleUSBXDCI kernelcache VA {va_slid:#x} (+slide)')
        return blob[at : at + size]

    xdci_vptr = 0xFFFFFFF005EF3710
    xdci_vt_unslid = struct.unpack(f'<{XDCI_VTABLE_LEN}Q', read_slid(xdci_vptr, XDCI_VTABLE_LEN * 8))
    require(
        all(xdci_vt_unslid) and read_slid(xdci_vptr + XDCI_VTABLE_LEN * 8, 16) == bytes(16),
        'unexpected AppleUSBXDCI vtable extent or boundary',
    )
    pure_target = xdci_vt_unslid[EXPECTED_XDCI_PURE_SLOTS[0]]
    pure = [i for i, va in enumerate(xdci_vt_unslid) if va == pure_target]
    require(pure == EXPECTED_XDCI_PURE_SLOTS, f'unexpected AppleUSBXDCI abstract slots: {pure}')

    xdci_vt_slid = [va - PRELINK_SLIDE for va in xdci_vt_unslid]
    # Verify AppleUSBXDCI::C2 stores vptr 0xfffffff006ef3710 and returns
    c2_slid = 0xFFFFFFF0055420B4
    c2_words = struct.unpack('<8I', read_slid(c2_slid, 32))
    require(
        c2_words[0] == 0xA9BF7BFD
        and c2_words[1] == 0x910003FD
        and c2_words[5] == 0xF9000008
        and c2_words[7] == 0xD65F03C0,
        'AppleUSBXDCI C2 constructor signature mismatch',
    )
    # Verify D2 (slot 0), start (slot 86), handleCableConnected (204), handleCableDisconnected (205),
    # and controllerReset (263) addresses against 21H461 audit.
    require(
        xdci_vt_slid[0] == 0xFFFFFFF0055420D8
        and xdci_vt_slid[14] == 0xFFFFFFF0055439AC
        and xdci_vt_slid[86] == 0xFFFFFFF005542F30
        and xdci_vt_slid[204] == 0xFFFFFFF00518285C
        and xdci_vt_slid[205] == 0xFFFFFFF005181F14
        and xdci_vt_slid[263] == 0xFFFFFFF00554DBD4,
        'AppleUSBXDCI 21H461 vtable anchor mismatch',
    )
    # Verify member offsets (+0x230 map, +0x238 regVa, +0x2410 params) inside AppleUSBXDCI::start.
    # 0x5542fec: ldr w8, [x19, #9232] (0x2410); 0x5543014: ldr x8, [x19, #560]; 0x554301c: ldr x8, [x19, #568]
    require(
        struct.unpack('<I', read_slid(0xFFFFFFF005542FEC, 4))[0] == 0xB9641268
        and struct.unpack('<I', read_slid(0xFFFFFFF005543014, 4))[0] == 0xF9411A68
        and struct.unpack('<I', read_slid(0xFFFFFFF00554301C, 4))[0] == 0xF9411E68,
        'AppleUSBXDCI 21H461 member offset signature mismatch',
    )

    fixed_bindings: dict[str, int] = {
        '__ZN12AppleUSBXDCIC2EPK11OSMetaClass': c2_slid,
        '__ZN12AppleUSBXDCID2Ev': xdci_vt_slid[0],
        '__ZN12AppleUSBXDCI10gMetaClassE': 0xFFFFFFF006B29010,
        '__ZTV12AppleUSBXDCI': xdci_vptr - 16,
    }
    return xdci_vptr, xdci_vt_slid, fixed_bindings


def write_usb_xdci_abi_header() -> Path:
    lines = [
        '// SPDX-License-Identifier: BSD-2-Clause-Patent',
        '// Generated from 21H461 AppleUSBXDCI vtable and AppleT8011USBXDCI audit.',
        '#pragma once',
        '#include <IOKit/IOService.h>',
        'static constexpr unsigned kXdciRegMapOff = 0x230u;',
        'static constexpr unsigned kXdciRegVaOff = 0x238u;',
        'static constexpr unsigned kXdciParamsOff = 0x2410u;',
        'class AppleUSBXDCI : public IOService {',
        ' OSDeclareAbstractStructors(AppleUSBXDCI)',
        ' unsigned char originalPrivate[0x2440 - sizeof(IOService)];',
        'public:',
        ' void free() override;',
        ' bool init(OSDictionary *properties = nullptr) override;',
        ' IOReturn setProperties(OSObject *) override;',
        ' bool willTerminate(IOService *, IOOptionBits) override;',
        ' bool start(IOService *) override;',
        ' void stop(IOService *) override;',
        ' IOWorkLoop *getWorkLoop() const override;',
        ' IOReturn callPlatformFunction(const OSSymbol *, bool, void *, void *, void *, void *) override;',
    ]
    for i in range(168, XDCI_VTABLE_LEN):
        if i == 179:
            lines.append(' virtual bool isTransportActive() = 0;')
        elif i == 204:
            lines.append(' virtual IOReturn handleCableConnected();')
        elif i == 205:
            lines.append(' virtual IOReturn handleCableDisconnected();')
        elif i == 255:
            lines.append(' virtual bool isPowerActive() = 0;')
        elif i == 256:
            lines.append(' virtual IOReturn powerOn() = 0;')
        elif i == 257:
            lines.append(' virtual IOReturn powerOff() = 0;')
        elif i == 258:
            lines.append(' virtual void configureParameters() = 0;')
        elif i == 263:
            lines.append(' virtual IOReturn controllerReset();')
        elif i == 264:
            lines.append(' virtual void enablePeriodicMode() = 0;')
        elif i == 265:
            lines.append(' virtual void disablePeriodicMode() = 0;')
        else:
            lines.append(
                f' virtual __attribute__((deprecated("Unqualified ABI: never call from source"))) void opaque{i}();'
            )
    lines.append('};')
    lines.append('static_assert(sizeof(AppleUSBXDCI) == 0x2440, "Original AppleUSBXDCI instance size");')
    header = OUT / 'OriginalUsbXdciABI.h'
    header.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return header


def audit_usb_xhci_kernelcache(kc_path: Path) -> tuple[int, list[int], dict[str, int]]:
    """Verify exact 21H461 AppleUSBXHCI ABI (0xe48 bytes, 299 vtable slots, 0 pure slots)."""
    blob = kc_path.read_bytes()
    img = macho(blob)

    def read_slid(va_slid: int, size: int) -> bytes:
        at = backed_offset(img['segments'], va_slid + PRELINK_SLIDE, size, len(blob))
        require(at is not None, f'unbacked AppleUSBXHCI kernelcache VA {va_slid:#x} (+slide)')
        return blob[at : at + size]

    xhci_vptr = 0xFFFFFFF005DD4D48
    xhci_vt_unslid = struct.unpack(f'<{XHCI_VTABLE_LEN}Q', read_slid(xhci_vptr, XHCI_VTABLE_LEN * 8))
    require(
        all(xhci_vt_unslid) and read_slid(xhci_vptr + XHCI_VTABLE_LEN * 8, 24) == bytes(24),
        'unexpected AppleUSBXHCI vtable extent or boundary',
    )
    xhci_vt_slid = [va - PRELINK_SLIDE for va in xhci_vt_unslid]

    c2_slid = 0xFFFFFFF004EBDB40
    c2_words = struct.unpack('<8I', read_slid(c2_slid, 32))
    require(
        c2_words[0] == 0xA9BF7BFD
        and c2_words[1] == 0x910003FD
        and c2_words[5] == 0xF9000008
        and c2_words[7] == 0xD65F03C0,
        'AppleUSBXHCI C2 constructor signature mismatch',
    )
    require(
        xhci_vt_slid[0] == 0xFFFFFFF004EBDB84
        and xhci_vt_slid[14] == 0xFFFFFFF004EC0808
        and xhci_vt_slid[86] == 0xFFFFFFF004EBDC60
        and xhci_vt_slid[188] == 0xFFFFFFF004E1D5AC
        and xhci_vt_slid[291] == 0xFFFFFFF004ECF424
        and xhci_vt_slid[293] == 0xFFFFFFF004ECF438,
        'AppleUSBXHCI 21H461 vtable anchor mismatch',
    )

    fixed_bindings: dict[str, int] = {
        '__ZN12AppleUSBXHCIC2EPK11OSMetaClass': c2_slid,
        '__ZN12AppleUSBXHCID2Ev': xhci_vt_slid[0],
        '__ZN12AppleUSBXHCI10gMetaClassE': 0xFFFFFFF006AF5468,
    }
    return xhci_vptr, xhci_vt_slid, fixed_bindings


def write_usb_xhci_abi_header() -> Path:
    lines = [
        '// SPDX-License-Identifier: BSD-2-Clause-Patent',
        '// Generated from 21H461 AppleUSBXHCI vtable audit.',
        '#pragma once',
        '#include <IOKit/IOService.h>',
        'class AppleUSBXHCI : public IOService {',
        ' OSDeclareAbstractStructors(AppleUSBXHCI)',
        ' unsigned char originalPrivate[0xe48 - sizeof(IOService)];',
        'public:',
        ' void free() override;',
        ' bool init(OSDictionary *properties = nullptr) override;',
        ' IOReturn setProperties(OSObject *) override;',
        ' bool didTerminate(IOService *, IOOptionBits, bool *) override;',
        ' void systemWillShutdown(IOOptionBits) override;',
        ' void registerService(IOOptionBits options = 0) override;',
        ' bool start(IOService *) override;',
        ' void stop(IOService *) override;',
        ' bool open(IOService *, IOOptionBits = 0, void * = nullptr) override;',
        ' void close(IOService *, IOOptionBits = 0) override;',
        ' bool handleOpen(IOService *, IOOptionBits, void *) override;',
        ' void handleClose(IOService *, IOOptionBits) override;',
        ' bool handleIsOpen(const IOService *) const override;',
        ' bool terminate(IOOptionBits options = 0) override;',
        ' bool matchPropertyTable(OSDictionary *, SInt32 *) override;',
        ' IOWorkLoop *getWorkLoop() const override;',
        ' IOReturn message(UInt32, IOService *, void * = nullptr) override;',
        ' IOReturn messageClients(UInt32, void * = nullptr, vm_size_t = 0) override;',
        ' void PMstop() override;',
        ' IOReturn setPowerState(unsigned long, IOService *) override;',
        ' unsigned long maxCapabilityForDomainState(IOPMPowerFlags) override;',
        ' IOReturn powerStateDidChangeTo(IOPMPowerFlags, unsigned long, IOService *) override;',
    ]
    for i in range(168, XHCI_VTABLE_LEN):
        if i == 188:
            lines.append(' virtual uint32_t desiredPower();')
        elif i == 291:
            lines.append(' virtual uint64_t read64(void *base, uint32_t offset);')
        elif i == 293:
            lines.append(' virtual void write64(void *base, uint32_t offset, uint64_t value);')
        else:
            lines.append(
                f' virtual __attribute__((deprecated("Unqualified ABI: never call from source"))) void opaque{i}();'
            )
    lines.append('};')
    lines.append('static_assert(sizeof(AppleUSBXHCI) == 0xe48, "Original AppleUSBXHCI instance size");')
    header = OUT / 'OriginalUsbXhciABI.h'
    header.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return header


def write_abi_header(pure: list[int]) -> Path:
    lines = [
        '// SPDX-License-Identifier: BSD-2-Clause-Patent',
        '// Generated from 21H461 IOMobileFramebufferLegacy vtable audit.',
        '#pragma once',
        '#include <IOKit/IOService.h>',
        '#include <libkern/libkern.h>',
        'struct OriginalLegacySwapRequest;',
        'struct OriginalLegacyStateRequest { uint32_t skipRequested, requested, skipPowered, powered; uint8_t changed; uint8_t pad[11]; };',
        'static constexpr unsigned kLegacyVsyncClients = 5592;',
        'static constexpr unsigned kRequestRect0 = 17, kRequestRect1 = 81, kRequestMasks = 792, kRequestOptions = 804, kRequestDims = 816, kRequestSurfaces = 2624, kRequestNext = 2960;',
        '#define NATIVE_LEGACY_LEAVES(LEAF) LEAF(211) LEAF(245) LEAF(246) LEAF(306) LEAF(307) LEAF(338) LEAF(345)',
        'class IOMobileFramebufferLegacy : public IOService {',
        ' OSDeclareAbstractStructors(IOMobileFramebufferLegacy)',
        ' unsigned char originalPrivate[0x18a0 - sizeof(IOService)];',
        'public:',
        ' void installBootDimensions(uint32_t width, uint32_t height) {',
        '  *reinterpret_cast<uint32_t *>(reinterpret_cast<unsigned char *>(this) + 5808) = width;',
        '  *reinterpret_cast<uint32_t *>(reinterpret_cast<unsigned char *>(this) + 5812) = height;',
        ' }',
        ' const OriginalLegacySwapRequest *pendingSwapRequest() const {',
        '  const OriginalLegacySwapRequest *request = nullptr;',
        '  memcpy(&request, reinterpret_cast<const unsigned char *>(this) + 5480, sizeof(request));',
        '  return request;',
        ' }',
        ' const OriginalLegacySwapRequest *queuedAfter(const OriginalLegacySwapRequest *request) const {',
        '  if (!request) return nullptr;',
        '  const OriginalLegacySwapRequest *next = nullptr;',
        '  memcpy(&next, reinterpret_cast<const unsigned char *>(request) + kRequestNext, sizeof(next));',
        '  return next;',
        ' }',
        ' bool activateOnlyPendingSwap(const OriginalLegacySwapRequest *request) {',
        '  auto self = reinterpret_cast<unsigned char *>(this);',
        '  auto bytes = reinterpret_cast<const unsigned char *>(request);',
        '  const void *current = nullptr, *head = nullptr, *tail = nullptr, *next = nullptr, *previous = nullptr;',
        '  memcpy(&current, self + 5472, 8); memcpy(&head, self + 5480, 8); memcpy(&tail, self + 5488, 8);',
        '  if (!request || current || head != request) return false;',
        '  memcpy(&next, bytes + 2960, 8); memcpy(&previous, bytes + 2968, 8);',
        '  if (previous != self + 5480) return false;',
        '  if (next) {',
        '   const void *link = self + 5480;',
        '   memcpy(const_cast<unsigned char *>(reinterpret_cast<const unsigned char *>(next)) + 2968, &link, 8);',
        '  } else if (tail != bytes + 2960) return false;',
        '  memcpy(self + 5472, &request, 8);',
        '  if (next) { memcpy(self + 5480, &next, 8); }',
        '  else { const void *empty = nullptr, *emptyTail = self + 5480; memcpy(self + 5480, &empty, 8); memcpy(self + 5488, &emptyTail, 8); }',
        '  return true;',
        ' }',
        ' void free() override;',
        ' bool init(OSDictionary *properties = nullptr) override;',
        ' IOReturn setProperties(OSObject *) override;',
        ' void systemWillShutdown(IOOptionBits) override;',
        ' IOService *probe(IOService *, SInt32 *) override;',
        ' bool start(IOService *) override;',
        ' void stop(IOService *) override;',
        ' IOWorkLoop *getWorkLoop() const override;',
        ' IOReturn newUserClient(task_t, void *, UInt32, IOUserClient **) override;',
        ' IOReturn setPowerState(unsigned long, IOService *) override;',
    ]
    for i in range(168, LEGACY_VTABLE_LEN):
        if i == 184:
            lines.append(' virtual bool isMainDisplay();')
        elif i == 188:
            lines.append(' virtual IOReturn getDotPitch(uint32_t *);')
        elif i == 213:
            lines.append(' virtual IOReturn supportedFrameInfo(uint32_t, uint32_t *, char *, uint32_t *) = 0;')
        elif i == 249:
            lines.append(' virtual void getDisplayDimensions(uint32_t *, uint32_t *);')
        elif i == 288:
            lines.append(' virtual bool startHardware();')
        elif i == 290:
            lines.append(' virtual void kickSwapQueue();')
        elif i == 295:
            lines.append(' virtual void completeCurrentSwap();')
        elif i == 296:
            lines.append(' virtual bool validateSwap(const OriginalLegacySwapRequest *);')
        elif i == 301:
            lines.append(' virtual bool getRefreshAttributes(uint64_t *, bool);')
        elif i == 337:
            lines.append(' virtual IOReturn collectCompletionReports(uint32_t, void *, uint32_t *, uint32_t) = 0;')
        elif i == 354:
            lines.append(' virtual int applyStateRequest(OriginalLegacyStateRequest *, bool);')
        elif i in pure:
            lines.append(f' virtual __attribute__((noreturn)) void opaque{i}() = 0;')
        else:
            lines.append(f' virtual __attribute__((deprecated("Unclassified ABI"))) void opaque{i}();')
    lines.append('};')
    lines.append('static_assert(sizeof(IOMobileFramebufferLegacy) == 0x18a0, "Actual original instance extent");')
    header = OUT / 'OriginalLegacyFramebufferABI.h'
    header.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return header




def audit_accelerator_kernelcache(kc_path: Path) -> dict[str, int]:
    """Verify exact 21H461 IOAcceleratorES base bindings (136 B, 168 vtable slots, 0 operational overrides)."""
    raw = kc_path.read_bytes()
    im = macho(raw)
    segs = im['segments']

    def read_slid(prelinked_va: int, n: int) -> bytes:
        at = backed_offset(segs, prelinked_va + PRELINK_SLIDE, n, len(raw))
        return raw[at : at + n]

    expected = {
        'C2': (0xFFFFFFF004BD3B20, '9ed90924d429e607b964fdc110c4b6f7bedf6ade17ec2b021ed60279b42987ec'),
        'D2': (0xFFFFFFF004BD3B64, '456b2a9a418a432e7f58612f92318c20a88f5292ccbfe294a1f5f0404a300617'),
        'getMetaClass': (0xFFFFFFF004BD3BAC, '9daad2c67183fcc551bd461dac5b03fd1fc140c96995a09ec2a54d59532c0ce9'),
    }
    for label, (va, digest) in expected.items():
        got = hashlib.sha256(read_slid(va, 32)).hexdigest()
        require(got == digest, f'21H461 IOAcceleratorES {label} hash mismatch: {got} != {digest}')

    # Confirm vtable slots 0 (D2) and 7 (getMetaClass) at slid IOAcceleratorES vptr 0xfffffff005d439a0
    vptr_prelinked = 0xFFFFFFF005D439A0
    vt_raw = struct.unpack('<8Q', read_slid(vptr_prelinked, 64))
    require(
        (vt_raw[0] - PRELINK_SLIDE) == 0xFFFFFFF004BD3B64
        and (vt_raw[7] - PRELINK_SLIDE) == 0xFFFFFFF004BD3BAC,
        '21H461 IOAcceleratorES vtable D2/getMetaClass slot mismatch',
    )
    return {
        '__ZN15IOAcceleratorESC2EPK11OSMetaClass': 0xFFFFFFF004BD3B20,
        '__ZN15IOAcceleratorESD2Ev': 0xFFFFFFF004BD3B64,
        '__ZN15IOAcceleratorES10gMetaClassE': 0xFFFFFFF006AEB688,
    }


