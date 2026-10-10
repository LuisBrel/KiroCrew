import SwiftUI
import WidgetKit

struct AtlasEntry: TimelineEntry { let date: Date; let openCount: Int }
struct AtlasTimeline: TimelineProvider {
    func placeholder(in context: Context) -> AtlasEntry { AtlasEntry(date: .now, openCount: 3) }
    func getSnapshot(in context: Context, completion: @escaping (AtlasEntry) -> Void) { completion(placeholder(in: context)) }
    func getTimeline(in context: Context, completion: @escaping (Timeline<AtlasEntry>) -> Void) {
        completion(Timeline(entries: [AtlasEntry(date: .now, openCount: 3)], policy: .after(.now.addingTimeInterval(900))))
    }
}
struct AtlasWidgetView: View {
    let entry: AtlasEntry
    var body: some View {
        VStack(alignment: .leading) { Label("Atlas Demo", systemImage: "checklist"); Text("\(entry.openCount) open tasks").font(.title2).bold() }
            .containerBackground(.fill.tertiary, for: .widget)
            .widgetURL(URL(string: "atlas://tasks"))
            .accessibilityElement(children: .combine)
    }
}
struct AtlasSummaryWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "AtlasSummary", provider: AtlasTimeline()) {
            AtlasWidgetView(entry: $0)
        }
        .configurationDisplayName("Atlas Reference Tasks")
        .description("Demonstration task count from local reference fixtures, not synchronized data.")
        .supportedFamilies([.systemSmall, .accessoryRectangular])
    }
}

@main struct AtlasWidgetBundle: WidgetBundle {
    var body: some Widget { AtlasSummaryWidget() }
}
