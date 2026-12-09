import XCTest
@testable import NetDoctor

final class LatencyMonitorTests: XCTestCase {
    func testPingUsesAResponseTimeoutRatherThanTTL() {
        XCTAssertEqual(LatencyMonitor.pingArguments(host: "1.1.1.1"), ["-c", "1", "-W", "2000", "1.1.1.1"])
    }

    func testParsesNormalPingLatency() {
        XCTAssertEqual(LatencyMonitor.latency(from: "64 bytes from 1.1.1.1: time=12.34 ms"), 12.34)
    }

    func testParsesSubMillisecondPingLatency() {
        XCTAssertEqual(LatencyMonitor.latency(from: "64 bytes from 1.1.1.1: time<1 ms"), 1)
    }

    func testMissingLatencyIsPacketLoss() {
        XCTAssertNil(LatencyMonitor.latency(from: "Request timeout for icmp_seq 0"))
    }
}
