//
//  SystemAudioCapturerTests.swift
//  MeetingNotifierTests
//
//  Copyright (c) 2025 Strategic Nerds. All rights reserved.
//

import AVFoundation
import XCTest
@testable import MeetingNotifier

/// The tap delivers stereo audio; the engines read only channel 0. Dropping a
/// channel instead of averaging would lose a speaker panned to one side.
final class SystemAudioCapturerTests: XCTestCase {

    func testInterleavedStereoIsAveragedIntoMono() throws {
        let format = try XCTUnwrap(AVAudioFormat(commonFormat: .pcmFormatFloat32, sampleRate: 48000,
                                                 channels: 2, interleaved: true))
        let buffer = try XCTUnwrap(AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 3))
        buffer.frameLength = 3
        let samples = try XCTUnwrap(buffer.floatChannelData)[0]
        // L, R pairs: silence on the left for the second frame.
        let values: [Float] = [0.2, 0.6, 0.0, 0.8, -0.4, 0.4]
        for (i, v) in values.enumerated() { samples[i] = v }

        let mono = try XCTUnwrap(SystemAudioCapturer.monoBuffer(from: buffer))

        XCTAssertEqual(mono.format.channelCount, 1)
        XCTAssertEqual(mono.format.sampleRate, 48000)
        XCTAssertEqual(mono.frameLength, 3)
        let out = try XCTUnwrap(mono.floatChannelData)[0]
        XCTAssertEqual(out[0], 0.4, accuracy: 1e-6)
        XCTAssertEqual(out[1], 0.4, accuracy: 1e-6)
        XCTAssertEqual(out[2], 0.0, accuracy: 1e-6)
    }

    func testNonInterleavedStereoIsAveragedIntoMono() throws {
        let format = try XCTUnwrap(AVAudioFormat(commonFormat: .pcmFormatFloat32, sampleRate: 44100,
                                                 channels: 2, interleaved: false))
        let buffer = try XCTUnwrap(AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 2))
        buffer.frameLength = 2
        let channels = try XCTUnwrap(buffer.floatChannelData)
        channels[0][0] = 1.0; channels[0][1] = 0.0
        channels[1][0] = 0.0; channels[1][1] = -0.5

        let mono = try XCTUnwrap(SystemAudioCapturer.monoBuffer(from: buffer))

        XCTAssertEqual(mono.format.sampleRate, 44100)
        let out = try XCTUnwrap(mono.floatChannelData)[0]
        XCTAssertEqual(out[0], 0.5, accuracy: 1e-6)
        XCTAssertEqual(out[1], -0.25, accuracy: 1e-6)
    }
}
