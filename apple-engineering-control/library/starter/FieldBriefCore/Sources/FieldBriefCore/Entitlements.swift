import Foundation

public enum EntitlementStatus: Equatable, Sendable {
    case free, verifiedPro, unavailable
}
public enum Feature: Sendable {
    case createActiveJob, customizeReport, readExisting, exportExisting, backup, deleteData
}
public enum FeaturePolicy {
    public static let freeActiveJobLimit = 3
    /// Pure policy. A verified StoreKit adapter, not a preference flag, supplies status.
    public static func allows(_ feature: Feature, status: EntitlementStatus,
                              activeJobCount: Int = 0) -> Bool {
        switch feature {
        case .readExisting, .exportExisting, .backup, .deleteData:
            return true
        case .customizeReport:
            return status == .verifiedPro
        case .createActiveJob:
            guard activeJobCount >= 0 else { return false }
            return status == .verifiedPro || activeJobCount < freeActiveJobLimit
        }
    }
}
