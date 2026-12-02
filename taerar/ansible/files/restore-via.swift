import Foundation
import IOKit.hid

struct RestoreError: Error, CustomStringConvertible {
    let description: String
    init(_ description: String) { self.description = description }
}

final class Keyboard {
    private let device: IOHIDDevice
    private let runLoop = CFRunLoopGetCurrent()!
    private let report = UnsafeMutablePointer<UInt8>.allocate(capacity: 32)
    private var response: [UInt8]?

    init() throws {
        let manager = IOHIDManagerCreate(kCFAllocatorDefault, 0)
        IOHIDManagerSetDeviceMatching(manager, [
            kIOHIDVendorIDKey: 0x3434, kIOHIDProductIDKey: 0x0611,
            kIOHIDPrimaryUsagePageKey: 0xFF60, kIOHIDPrimaryUsageKey: 0x61,
        ] as CFDictionary)
        let devices = IOHIDManagerCopyDevices(manager) as? Set<IOHIDDevice> ?? []
        guard devices.count == 1, let device = devices.first else {
            throw RestoreError("Connect exactly one Keychron Q1 Pro ISO RGB Knob in Cable mode (found \(devices.count)).")
        }
        let status = IOHIDDeviceOpen(device, 0)
        guard status == kIOReturnSuccess else {
            throw RestoreError("Unable to open the keyboard's VIA interface (IOKit status \(status)).")
        }
        self.device = device
        IOHIDDeviceRegisterInputReportCallback(device, report, 32, { context, result, _, _, id, bytes, count in
            guard let context, result == kIOReturnSuccess, id == 0, count == 32 else { return }
            let keyboard = Unmanaged<Keyboard>.fromOpaque(context).takeUnretainedValue()
            keyboard.response = Array(UnsafeBufferPointer(start: bytes, count: count))
            CFRunLoopStop(keyboard.runLoop)
        }, Unmanaged.passUnretained(self).toOpaque())
        IOHIDDeviceScheduleWithRunLoop(device, runLoop, CFRunLoopMode.defaultMode.rawValue)
    }

    deinit {
        IOHIDDeviceUnscheduleFromRunLoop(device, runLoop, CFRunLoopMode.defaultMode.rawValue)
        IOHIDDeviceClose(device, 0)
        report.deallocate()
    }

    func command(_ opcode: UInt8, _ arguments: [UInt8] = [], echo: Int = 0) throws -> [UInt8] {
        let request = [opcode] + arguments
        let packet = request + Array(repeating: UInt8(0), count: 32 - request.count)
        response = nil
        let status = IOHIDDeviceSetReport(device, kIOHIDReportTypeOutput, 0, packet, packet.count)
        guard status == kIOReturnSuccess else {
            throw RestoreError("VIA command \(opcode) could not send a report (IOKit status \(status)).")
        }
        if response == nil {
            CFRunLoopRunInMode(.defaultMode, 1, false)
        }
        guard let response, response.prefix(1 + echo).elementsEqual(request.prefix(1 + echo)) else {
            throw RestoreError("VIA command \(opcode) returned an unexpected response or timed out.")
        }
        return response
    }
}

private let layerCount = 4
private let layerSize = 96
private let macroCount = 16

struct Layout: Decodable {
    let vendorProductId: UInt32
    let layers: [[String]]
    let macros: [String]
    let encoders: [[[String]]]

    func validate() throws {
        guard vendorProductId == 0x34340611,
              layers.count == layerCount, layers.allSatisfy({ $0.count == layerSize }),
              encoders.count == 1, let knob = encoders.first,
              knob.count == layerCount, knob.allSatisfy({ $0.count == 2 }),
              macros.count == macroCount, macros.allSatisfy({ $0.isEmpty }) else {
            throw RestoreError("Expected a Q1 Pro ISO Knob export with four 96-entry layers, one knob, and 16 empty macros.")
        }
    }
}

func bigEndian(_ number: Int) -> [UInt8] {
    [UInt8(number >> 8), UInt8(truncatingIfNeeded: number)]
}

func word(_ high: UInt8, _ low: UInt8) -> Int {
    (Int(high) << 8) | Int(low)
}

func keycode(_ name: String, protocolVersion: Int) throws -> Int {
    // VIA app dictionaries v10.ts and v11.ts. Include the keycodes used by this export.
    let basic: [String: Int] = [
        "KC_NO": 0, "KC_TRNS": 1,
        "KC_ENT": 0x28, "KC_ESC": 0x29, "KC_BSPC": 0x2a, "KC_TAB": 0x2b, "KC_SPC": 0x2c,
        "KC_MINS": 0x2d, "KC_EQL": 0x2e, "KC_LBRC": 0x2f, "KC_RBRC": 0x30, "KC_BSLS": 0x31,
        "KC_SCLN": 0x33, "KC_QUOT": 0x34, "KC_GRV": 0x35, "KC_COMM": 0x36, "KC_DOT": 0x37,
        "KC_SLSH": 0x38, "KC_CAPS": 0x39, "KC_HOME": 0x4a, "KC_PGUP": 0x4b, "KC_DEL": 0x4c,
        "KC_END": 0x4d, "KC_PGDN": 0x4e, "KC_RGHT": 0x4f, "KC_LEFT": 0x50, "KC_DOWN": 0x51,
        "KC_UP": 0x52, "KC_NUBS": 0x64,
        "KC_MUTE": 0xa8, "KC_VOLU": 0xa9, "KC_VOLD": 0xaa, "KC_MNXT": 0xab,
        "KC_MPRV": 0xac, "KC_MPLY": 0xae, "KC_BRIU": 0xbd, "KC_BRID": 0xbe,
        "KC_LCTL": 0xe0, "KC_LSFT": 0xe1, "KC_LALT": 0xe2, "KC_LGUI": 0xe3,
        "KC_RCTL": 0xe4, "KC_RSFT": 0xe5, "KC_RALT": 0xe6,
    ]
    if let value = basic[name] { return value }
    if name.hasPrefix("KC_"), name.count == 4, let ascii = name.last?.asciiValue {
        if (65...90).contains(ascii) { return Int(ascii - 65) + 0x04 }
        if (49...57).contains(ascii) { return Int(ascii - 49) + 0x1e }
        if ascii == 48 { return 0x27 }
    }
    if name.hasPrefix("KC_F"), let index = Int(name.dropFirst(4)), (1...12).contains(index) {
        return 0x3a + index - 1
    }
    let rgb = ["RGB_TOG", "RGB_MOD", "RGB_RMOD", "RGB_HUI", "RGB_HUD", "RGB_SAI",
               "RGB_SAD", "RGB_VAI", "RGB_VAD", "RGB_SPI", "RGB_SPD"]
    if let index = rgb.firstIndex(of: name) { return (protocolVersion == 10 ? 0x5cc2 : 0x7820) + index }
    if name == "MAGIC_TOGGLE_NKRO" { return protocolVersion == 10 ? 0x5c14 : 0x7013 }
    if name.hasPrefix("MO("), name.hasSuffix(")"),
       let index = Int(name.dropFirst(3).dropLast()), (0..<layerCount).contains(index) {
        return (protocolVersion == 10 ? 0x5100 : 0x5220) + index
    }
    if name.hasPrefix("CUSTOM("), name.hasSuffix(")"),
       let index = Int(name.dropFirst(7).dropLast()), (0..<16).contains(index) {
        return (protocolVersion == 10 ? 0x5f80 : 0x7f00) + index
    }
    throw RestoreError("Unsupported keycode \(name).")
}

struct ReportChange: Codable {
    let read: UInt8
    let write: UInt8
    let address: [UInt8]
    let before: [UInt8]
    let after: [UInt8]

    var identifier: [UInt8] { [read] + address }

    func readBack(_ keyboard: Keyboard) throws -> [UInt8] {
        let reply = try keyboard.command(read, address, echo: address.count)
        return Array(reply.dropFirst(address.count + 1).prefix(after.count))
    }

    func apply(_ keyboard: Keyboard, reverting: Bool = false) throws {
        let data = reverting ? before : after
        _ = try keyboard.command(write, address + data, echo: address.count)
        guard try readBack(keyboard) == data else {
            throw RestoreError("Read-back verification failed for VIA command \(write), address \(address).")
        }
    }
}

func plan(_ keyboard: Keyboard, _ layout: Layout, _ protocolVersion: Int) throws -> [ReportChange] {
    var changes: [ReportChange] = []
    func compare(_ read: UInt8, _ write: UInt8, _ address: [UInt8], _ desired: [UInt8]) throws {
        let reply = try keyboard.command(read, address, echo: address.count)
        let current = Array(reply.dropFirst(address.count + 1).prefix(desired.count))
        if current != desired {
            changes.append(ReportChange(read: read, write: write, address: address, before: current, after: desired))
        }
    }
    func compareBuffer(_ read: UInt8, _ write: UInt8, _ desired: [UInt8]) throws {
        for offset in stride(from: 0, to: desired.count, by: 28) {
            let bytes = Array(desired[offset..<min(offset + 28, desired.count)])
            try compare(read, write, bigEndian(offset) + [UInt8(bytes.count)], bytes)
        }
    }
    let keys = try layout.layers.flatMap { $0 }.flatMap { try bigEndian(keycode($0, protocolVersion: protocolVersion)) }
    guard try keyboard.command(0x11)[1] == UInt8(layerCount),
          try keyboard.command(0x0c)[1] == UInt8(macroCount) else {
        throw RestoreError("Keyboard layer or macro count does not match the backup.")
    }
    let macroSizeReply = try keyboard.command(0x0d)
    let macroSize = word(macroSizeReply[1], macroSizeReply[2])
    guard macroSize >= macroCount else { throw RestoreError("Invalid VIA macro buffer size.") }
    try compareBuffer(0x12, 0x13, keys)
    for (layer, directions) in layout.encoders[0].enumerated() {
        for (clockwise, name) in directions.enumerated() {
            let bytes = try bigEndian(keycode(name, protocolVersion: protocolVersion))
            try compare(0x14, 0x15, [UInt8(layer), 0, UInt8(clockwise)], bytes)
        }
    }
    try compareBuffer(0x0e, 0x0f, Array(repeating: 0, count: macroSize))
    return changes
}

func restore(_ keyboard: Keyboard, _ changes: [ReportChange]) throws {
    var attempted: [ReportChange] = []
    do {
        for change in changes {
            attempted.append(change)
            try change.apply(keyboard)
        }
    } catch {
        var rollbackFailed = false
        for change in attempted.reversed() {
            do {
                try change.apply(keyboard, reverting: true)
            } catch {
                rollbackFailed = true
            }
        }
        let status = rollbackFailed ? "Rollback could not be verified. Reconnect and rerun the restore." : "Previous settings restored."
        throw RestoreError("\(error) \(status)")
    }
}

struct KeyboardSnapshot: Codable {
    let protocolVersion: Int
    var changes: [ReportChange]

    init(version: Int) {
        protocolVersion = version
        changes = []
    }

    static func load(_ url: URL, version: Int) throws -> KeyboardSnapshot {
        let snapshot = try JSONDecoder().decode(Self.self, from: Data(contentsOf: url))
        guard snapshot.protocolVersion == version else {
            throw RestoreError("The VIA protocol no longer matches the saved keyboard snapshot.")
        }
        let valid = snapshot.changes.allSatisfy { change in
            guard change.address.count == 3, change.before.count == change.after.count,
                  (1...28).contains(change.before.count) else { return false }
            switch (change.read, change.write) {
            case (0x12, 0x13), (0x0e, 0x0f):
                return change.address[2] == UInt8(change.before.count)
            case (0x14, 0x15):
                return change.address[0] < layerCount && change.address[1] == 0
                    && change.address[2] < 2 && change.before.count == 2
            default:
                return false
            }
        }
        guard valid else { throw RestoreError("The VIA keyboard snapshot contains an invalid report.") }
        return snapshot
    }

    static func record(_ changes: [ReportChange], in url: URL, version: Int) throws {
        var snapshot = KeyboardSnapshot(version: version)
        if FileManager.default.fileExists(atPath: url.path) {
            snapshot = try load(url, version: version)
        }
        let recorded = Set(snapshot.changes.map { $0.identifier })
        snapshot.changes += changes.filter { !recorded.contains($0.identifier) }
        umask(0o077)
        try JSONEncoder().encode(snapshot).write(to: url, options: .atomic)
    }

    func undo(_ keyboard: Keyboard) throws {
        var pending: [ReportChange] = []
        for saved in changes.reversed() {
            let current = try saved.readBack(keyboard)
            if current != saved.before {
                pending.append(ReportChange(read: saved.read, write: saved.write, address: saved.address,
                                            before: current, after: saved.before))
            }
        }
        try restore(keyboard, pending)
    }
}

func connectedKeyboard() throws -> (Keyboard, Int) {
    let keyboard = try Keyboard()
    let reply = try keyboard.command(0x01)
    let version = word(reply[1], reply[2])
    guard [10, 11].contains(version) else {
        throw RestoreError("Unsupported VIA protocol \(version). This restore supports protocol 10 and 11.")
    }
    return (keyboard, version)
}

do {
    let args = Array(CommandLine.arguments.dropFirst())
    guard (args.count == 2 && ["--check", "--apply", "--validate", "--undo"].contains(args[0]))
            || (args.count == 3 && args[0] == "--apply") else {
        throw RestoreError("Usage: restore-via.swift --check|--apply|--validate layout.json [snapshot.json] or --undo snapshot.json")
    }
    if args[0] == "--undo" {
        let (keyboard, version) = try connectedKeyboard()
        let snapshot = try KeyboardSnapshot.load(URL(fileURLWithPath: args[1]), version: version)
        try snapshot.undo(keyboard)
        print("Previous VIA settings restored and verified.")
        exit(0)
    }
    let data = try Data(contentsOf: URL(fileURLWithPath: args[1]))
    let layout = try JSONDecoder().decode(Layout.self, from: data)
    try layout.validate()
    if args[0] == "--validate" {
        for version in [10, 11] {
            for name in layout.layers.flatMap({ $0 }) + layout.encoders[0].flatMap({ $0 }) {
                _ = try keycode(name, protocolVersion: version)
            }
        }
        print("VIA backup validated.")
    } else {
        let (keyboard, version) = try connectedKeyboard()
        let changes = try plan(keyboard, layout, version)
        if changes.isEmpty {
            print("Keyboard already matches the VIA backup.")
        } else if args[0] == "--apply" {
            if args.count == 3 {
                try KeyboardSnapshot.record(changes, in: URL(fileURLWithPath: args[2]), version: version)
            }
            try restore(keyboard, changes)
            print("Applied and verified \(changes.count) VIA report changes.")
        } else {
            print("Would apply \(changes.count) VIA report changes.")
        }
    }
} catch {
    FileHandle.standardError.write(Data("\(error)\n".utf8))
    exit(1)
}
