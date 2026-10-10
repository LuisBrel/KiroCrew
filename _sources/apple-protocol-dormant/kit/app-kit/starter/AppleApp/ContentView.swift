import SwiftUI
import FieldBriefCore

struct ContentView: View {
    @EnvironmentObject private var store: DemoStore
    @State private var showsNewJob = false
    @State private var title = ""
    @State private var errorMessage: String?
    var body: some View {
        NavigationStack {
            List {
                Section {
                    Label("Prototype — changes are not saved", systemImage: "exclamationmark.triangle")
                        .foregroundStyle(.primary)
                        .accessibilityIdentifier("prototype.warning")
                    Text("Camera, reports, backup and purchases still need implementation and device testing.")
                        .font(.footnote)
                }
                Section("Jobs") {
                    ForEach(store.jobs) { job in
                        NavigationLink(value: job.id) {
                            FBJobRow(job: job)
                        }
                        .accessibilityIdentifier("job.row.\(job.id.uuidString)")
                    }
                }
            }
            .navigationTitle("FieldBrief")
            .toolbar {
                Button("New job", systemImage: "plus") {
                    title = ""; errorMessage = nil; showsNewJob = true
                }.accessibilityIdentifier("job.new")
            }
            .navigationDestination(for: UUID.self) { id in
                if let job = store.jobs.first(where: { $0.id == id }) {
                    JobDetailView(job: job)
                } else { Text("Job not found") }
            }
            .sheet(isPresented: $showsNewJob) {
                NavigationStack {
                    Form {
                        TextField("Job title", text: $title).accessibilityIdentifier("job.title")
                        Text("This demonstration does not save after closing the app.").font(.footnote)
                        if let errorMessage {
                            Label(errorMessage, systemImage: "exclamationmark.circle").foregroundStyle(.primary)
                                .accessibilityIdentifier("job.error")
                        }
                    }
                    .navigationTitle("New job")
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button("Cancel") {
                                showsNewJob = false; title = ""; errorMessage = nil
                            }.accessibilityIdentifier("job.cancel")
                        }
                        ToolbarItem(placement: .confirmationAction) {
                            Button("Add") {
                                do {
                                    try store.add(title: title)
                                    title = ""; errorMessage = nil; showsNewJob = false
                                } catch { errorMessage = "Enter a title of 1–200 characters." }
                            }.accessibilityIdentifier("job.add")
                        }
                    }
                }
            }
        }
    }
}
struct JobDetailView: View {
    let job: Job
    var body: some View {
        List {
            Section("Prototype") {
                Text("Read-only sample. Connect the durable repository before editing real jobs.")
            }
            Section("Job") {
                Text(job.title)
                if !job.clientLabel.isEmpty { Text(job.clientLabel) }
                if !job.siteLabel.isEmpty { Text(job.siteLabel) }
            }
            ForEach(Array(job.observations.enumerated()), id: \.element.id) { index, item in
                Section("Item \(index + 1): \(item.title)") { Text(item.note) }
            }
            Section("Next implementation") {
                Text("Photo capture → durable storage → PDF → backup → verified purchase")
            }
        }
        .navigationTitle("Job details")
    }
}
