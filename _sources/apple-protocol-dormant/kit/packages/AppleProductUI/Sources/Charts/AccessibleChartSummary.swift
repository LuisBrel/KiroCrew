import Foundation

public struct ChartDatum: Equatable, Sendable {
    public let label: String
    public let value: Double
    public init(label: String, value: Double) { self.label = label; self.value = value }
}

public enum AccessibleChartSummary {
    public static func text(for values: [ChartDatum], unit: String) -> String {
        guard let maximum = values.max(by: { $0.value < $1.value }) else { return "No chart data" }
        let total = values.reduce(0) { $0 + $1.value }
        return "\(values.count) values, total \(total.formatted()) \(unit); highest \(maximum.label) at \(maximum.value.formatted()) \(unit)."
    }
}
