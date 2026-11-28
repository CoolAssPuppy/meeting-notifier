//
//  SystemAudioCapturer.swift
//  MeetingNotifier
//
//  Copyright (c) 2025 Strategic Nerds. All rights reserved.
//
//  Captures what other people say by tapping the Mac's audio output with a
//  Core Audio process tap (macOS 14.2+). macOS asks for System Audio Recording
//  the first time a tap starts, using NSAudioCaptureUsageDescription. Unlike a
//  ScreenCaptureKit stream it needs no Screen Recording permission, works in
//  the App Sandbox with the audio-input entitlement, and does not make macOS
//  treat the Mac as screen sharing, which held back meeting reminders.
//

import AVFoundation
import CoreAudio
import Foundation
import os

@MainActor
final class SystemAudioCapturer: ObservableObject {
    @Published private(set) var isCapturing = false

    /// Marks the tap's private aggregate device so `MeetingDetector` can skip it.
    nonisolated static let deviceUIDPrefix = "com.strategicnerds.meetingnotifier.systemaudio."

    private var session: TapSession?

    init() {}

    // MARK: - Capture lifecycle

    func startCapture(bufferHandler: @escaping @Sendable (AVAudioPCMBuffer) -> Void) async throws {
        guard !isCapturing else {
            Logger.audio.warning("startCapture() called while system audio capture is already running")
            return
        }
        isCapturing = true
        // Off the main actor: the first start waits in Core Audio until the
        // person answers the System Audio Recording prompt, and the menu bar
        // and window must keep working meanwhile.
        do {
            session = try await Task.detached(priority: .userInitiated) {
                try TapSession.start(bufferHandler: bufferHandler)
            }.value
            Logger.audio.info("System audio capture started (Core Audio tap)")
        } catch {
            isCapturing = false
            throw error
        }
    }

    func stopCapture() async {
        guard isCapturing else { return }
        isCapturing = false
        guard let session else { return }
        self.session = nil
        await Task.detached { session.stop() }.value
        Logger.audio.info("System audio capture stopped")
    }

}

// MARK: - Tap session

/// One process tap and the private aggregate device that reads it. Built and
/// torn down off the main actor; holds only Core Audio object IDs.
private final class TapSession: @unchecked Sendable {
    private var tapID = AudioObjectID(kAudioObjectUnknown)
    private var aggregateID = AudioObjectID(kAudioObjectUnknown)
    private var ioProcID: AudioDeviceIOProcID?
    private let queue = DispatchQueue(label: "com.strategicnerds.meetingnotifier.systemaudio", qos: .userInitiated)

    static func start(bufferHandler: @escaping @Sendable (AVAudioPCMBuffer) -> Void) throws -> TapSession {
        let session = TapSession()
        do {
            try session.create(bufferHandler: bufferHandler)
            return session
        } catch {
            session.stop()
            throw error
        }
    }

    func stop() {
        if aggregateID != kAudioObjectUnknown {
            if let ioProcID {
                AudioDeviceStop(aggregateID, ioProcID)
                AudioDeviceDestroyIOProcID(aggregateID, ioProcID)
            }
            AudioHardwareDestroyAggregateDevice(aggregateID)
        }
        if tapID != kAudioObjectUnknown {
            AudioHardwareDestroyProcessTap(tapID)
        }
        ioProcID = nil
        aggregateID = AudioObjectID(kAudioObjectUnknown)
        tapID = AudioObjectID(kAudioObjectUnknown)
    }

    private func create(bufferHandler: @escaping @Sendable (AVAudioPCMBuffer) -> Void) throws {
        // Everything the Mac plays except this app's own sounds.
        let excluded = Self.processObjectID(for: getpid()).map { [$0] } ?? []
        let description = CATapDescription(stereoGlobalTapButExcludeProcesses: excluded)
        description.name = "Meeting Notifier system audio"
        description.isPrivate = true
        description.muteBehavior = .unmuted

        var tap = AudioObjectID(kAudioObjectUnknown)
        try check(AudioHardwareCreateProcessTap(description, &tap), SystemAudioCaptureError.tapFailed)
        tapID = tap

        var format = AudioStreamBasicDescription()
        var formatSize = UInt32(MemoryLayout<AudioStreamBasicDescription>.size)
        var formatAddress = Self.address(kAudioTapPropertyFormat)
        try check(AudioObjectGetPropertyData(tap, &formatAddress, 0, nil, &formatSize, &format), SystemAudioCaptureError.tapFailed)
        guard let tapFormat = AVAudioFormat(streamDescription: &format) else {
            throw SystemAudioCaptureError.failedToStart("Unsupported tap format")
        }

        var aggregate: [String: Any] = [
            kAudioAggregateDeviceNameKey: "Meeting Notifier system audio",
            kAudioAggregateDeviceUIDKey: SystemAudioCapturer.deviceUIDPrefix + UUID().uuidString,
            kAudioAggregateDeviceIsPrivateKey: true,
            kAudioAggregateDeviceIsStackedKey: false,
            kAudioAggregateDeviceTapAutoStartKey: true,
            kAudioAggregateDeviceTapListKey: [[
                kAudioSubTapDriftCompensationKey: true,
                kAudioSubTapUIDKey: description.uuid.uuidString,
            ]],
        ]
        // Clock the device from the current output so the tap runs at its rate.
        if let outputUID = Self.defaultOutputDeviceUID() {
            aggregate[kAudioAggregateDeviceMainSubDeviceKey] = outputUID
            aggregate[kAudioAggregateDeviceSubDeviceListKey] = [[kAudioSubDeviceUIDKey: outputUID]]
        }

        var device = AudioObjectID(kAudioObjectUnknown)
        try check(AudioHardwareCreateAggregateDevice(aggregate as CFDictionary, &device), SystemAudioCaptureError.deviceFailed)
        aggregateID = device

        let receiver = TapReceiver(format: tapFormat, handler: bufferHandler)
        var procID: AudioDeviceIOProcID?
        try check(AudioDeviceCreateIOProcIDWithBlock(&procID, device, queue) { _, input, _, _, _ in
            receiver.receive(input)
        }, SystemAudioCaptureError.deviceFailed)
        ioProcID = procID

        try check(AudioDeviceStart(device, procID), SystemAudioCaptureError.deviceFailed)
    }

    private func check(_ status: OSStatus, _ failure: (OSStatus) -> SystemAudioCaptureError) throws {
        guard status == noErr else {
            Logger.audio.error("Core Audio tap setup failed: \(status)")
            throw failure(status)
        }
    }

    // MARK: - Core Audio lookups

    private static func address(_ selector: AudioObjectPropertySelector) -> AudioObjectPropertyAddress {
        AudioObjectPropertyAddress(mSelector: selector,
                                   mScope: kAudioObjectPropertyScopeGlobal,
                                   mElement: kAudioObjectPropertyElementMain)
    }

    private static func processObjectID(for pid: pid_t) -> AudioObjectID? {
        var address = address(kAudioHardwarePropertyTranslatePIDToProcessObject)
        var pid = pid
        var objectID = AudioObjectID(kAudioObjectUnknown)
        var size = UInt32(MemoryLayout<AudioObjectID>.size)
        let status = AudioObjectGetPropertyData(AudioObjectID(kAudioObjectSystemObject), &address,
                                                UInt32(MemoryLayout<pid_t>.size), &pid, &size, &objectID)
        return status == noErr && objectID != kAudioObjectUnknown ? objectID : nil
    }

    private static func defaultOutputDeviceUID() -> String? {
        var address = address(kAudioHardwarePropertyDefaultSystemOutputDevice)
        var deviceID = AudioObjectID(kAudioObjectUnknown)
        var size = UInt32(MemoryLayout<AudioObjectID>.size)
        guard AudioObjectGetPropertyData(AudioObjectID(kAudioObjectSystemObject), &address,
                                         0, nil, &size, &deviceID) == noErr else { return nil }
        var uidAddress = Self.address(kAudioDevicePropertyDeviceUID)
        var uid: Unmanaged<CFString>?
        size = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
        guard AudioObjectGetPropertyData(deviceID, &uidAddress, 0, nil, &size, &uid) == noErr,
              let uid else { return nil }
        return uid.takeRetainedValue() as String
    }
}

// MARK: - Downmix

extension SystemAudioCapturer {
    /// Averages every channel into one, which is what the engines and the
    /// energy tracker read. Handles interleaved and non-interleaved float audio.
    nonisolated static func monoBuffer(from source: AVAudioPCMBuffer) -> AVAudioPCMBuffer? {
        let frames = Int(source.frameLength)
        let channels = Int(source.format.channelCount)
        guard frames > 0, channels > 0,
              let input = source.floatChannelData,
              let monoFormat = AVAudioFormat(standardFormatWithSampleRate: source.format.sampleRate, channels: 1),
              let mono = AVAudioPCMBuffer(pcmFormat: monoFormat, frameCapacity: AVAudioFrameCount(frames)),
              let output = mono.floatChannelData?[0] else { return nil }
        mono.frameLength = AVAudioFrameCount(frames)

        let interleaved = source.format.isInterleaved
        let stride = source.stride
        for frame in 0..<frames {
            var sum: Float = 0
            for channel in 0..<channels {
                sum += interleaved
                    ? input[0][frame * stride + channel]
                    : input[channel][frame]
            }
            output[frame] = sum / Float(channels)
        }
        return mono
    }
}

// MARK: - IO block receiver

/// Lives on the Core Audio IO queue. Wraps each tap buffer without copying,
/// downmixes it, and hands it on.
private final class TapReceiver: @unchecked Sendable {
    private let format: AVAudioFormat
    private let handler: @Sendable (AVAudioPCMBuffer) -> Void
    private var hasLoggedFirstBuffer = false

    init(format: AVAudioFormat, handler: @escaping @Sendable (AVAudioPCMBuffer) -> Void) {
        self.format = format
        self.handler = handler
    }

    func receive(_ input: UnsafePointer<AudioBufferList>) {
        guard let wrapped = AVAudioPCMBuffer(pcmFormat: format, bufferListNoCopy: input, deallocator: nil),
              let mono = SystemAudioCapturer.monoBuffer(from: wrapped) else { return }
        if !hasLoggedFirstBuffer {
            hasLoggedFirstBuffer = true
            Logger.audio.info("System audio: first tap buffer received (frames: \(mono.frameLength), rate: \(self.format.sampleRate))")
        }
        handler(mono)
    }
}

// MARK: - Errors

enum SystemAudioCaptureError: LocalizedError {
    case tapFailed(OSStatus)
    case deviceFailed(OSStatus)
    case failedToStart(String)

    var errorDescription: String? {
        switch self {
        case .tapFailed(let status):
            return "System audio tap could not be created (\(status))"
        case .deviceFailed(let status):
            return "System audio device could not start (\(status))"
        case .failedToStart(let reason):
            return "System audio capture failed to start: \(reason)"
        }
    }
}
