import SwiftUI
import FieldBriefCore

struct FBJobRow: View {
    @Environment(\.dynamicTypeSize) private var textSize
    let job: Job
    var body: some View {
        VStack(alignment: .leading, spacing: FBSpacing.xs) {
            Text(job.title)
                .font(FBType.sectionTitle)
                .fixedSize(horizontal: false, vertical: true)
            if !job.siteLabel.isEmpty {
                Text(job.siteLabel)
                    .font(FBType.supporting)
                    .foregroundStyle(.primary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            if textSize.isAccessibilitySize {
                VStack(alignment: .leading, spacing: FBSpacing.xxs) { metadata }
            } else {
                HStack(alignment: .firstTextBaseline, spacing: FBSpacing.sm) { metadata }
            }
        }
        .padding(.vertical, FBSpacing.xxs)
        .accessibilityElement(children: .combine)
    }
    @ViewBuilder private var metadata: some View {
        // This starter deliberately does not claim durable persistence.
        FBStatusBadge(title: "In-memory draft", systemImage: "pencil")
        if !job.clientLabel.isEmpty {
            Text(job.clientLabel).font(FBType.metadata).foregroundStyle(.primary)
                .fixedSize(horizontal: false, vertical: true)
        }
    }
}
