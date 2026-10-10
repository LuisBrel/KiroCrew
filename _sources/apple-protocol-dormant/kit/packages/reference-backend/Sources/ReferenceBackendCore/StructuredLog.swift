import Foundation

public actor StructuredLogger {
    public init() {}
    public func event(level: String, message: String, requestID: String? = nil, fields: [String: String] = [:]) -> String {
        var payload = fields.filter { key, _ in !key.lowercased().contains("token") && !key.lowercased().contains("password") }
        payload["timestamp"] = ISO8601DateFormatter().string(from: Date())
        payload["level"] = level
        payload["message"] = message.replacingOccurrences(of: "\n", with: " ")
        if let requestID { payload["request_id"] = requestID }
        let data = try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
        return data.flatMap { String(data: $0, encoding: .utf8) } ?? "{\"level\":\"error\",\"message\":\"log_encoding_failed\"}"
    }
}
