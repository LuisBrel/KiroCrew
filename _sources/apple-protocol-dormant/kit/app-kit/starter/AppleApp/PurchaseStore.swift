import Foundation
import Combine
import StoreKit
import FieldBriefCore

/// Integration scaffold. Not connected to the demo UI; compile/test under Xcode.
@MainActor
final class PurchaseStore: ObservableObject {
    enum PurchaseError: Error { case unverifiedTransaction, wrongProduct }
    @Published private(set) var product: Product?
    @Published private(set) var entitlement: EntitlementStatus = .unavailable
    @Published private(set) var isBusy = false
    @Published private(set) var message: String?
    private let productID: String
    private var updatesTask: Task<Void, Never>?

    init(productID: String) {
        self.productID = productID
        updatesTask = Task { [weak self] in
            for await result in Transaction.updates {
                guard let self else { break }
                await self.handleUpdate(result)
            }
        }
    }
    deinit { updatesTask?.cancel() }

    func load() async {
        do {
            product = try await Product.products(for: [productID]).first
            if product == nil { message = "The purchase is currently unavailable." }
        } catch {
            message = "Unable to load the purchase. Existing documents remain accessible."
            // A product-loading network error is NOT a revocation.
        }
        await refreshEntitlement()
    }
    func refreshEntitlement() async {
        var found = false
        var verificationFailed = false
        for await result in Transaction.currentEntitlements {
            do {
                let transaction = try verified(result)
                if transaction.productID == productID, transaction.revocationDate == nil {
                    found = true
                }
            } catch { verificationFailed = true }
        }
        if found { entitlement = .verifiedPro }
        else if !verificationFailed { entitlement = .free }
        else {
            message = "Purchase verification is unavailable. Try Restore purchases."
            // Preserve a previously verified state instead of treating a verification error as refund.
            if entitlement != .verifiedPro { entitlement = .unavailable }
        }
    }
    func purchase() async {
        guard !isBusy, let product else { return }
        isBusy = true; message = nil
        defer { isBusy = false }
        do {
            switch try await product.purchase() {
            case .success(let result):
                let transaction = try verified(result)
                guard transaction.productID == productID else { throw PurchaseError.wrongProduct }
                await refreshEntitlement()
                await transaction.finish()
            case .pending:
                message = "Purchase awaiting approval. You can continue using your existing jobs."
            case .userCancelled:
                break
            @unknown default:
                message = "The purchase is not complete. Please try again."
            }
        } catch { message = "Purchase could not be verified. You have not been granted Pro access." }
    }
    func restore() async {
        guard !isBusy else { return }
        isBusy = true; defer { isBusy = false }
        do { try await AppStore.sync(); await refreshEntitlement() }
        catch { message = "Restore is unavailable. Please try again later." }
    }
    private func handleUpdate(_ result: VerificationResult<Transaction>) async {
        do {
            let transaction = try verified(result)
            guard transaction.productID == productID else { return }
            await refreshEntitlement()
            await transaction.finish()
        } catch { message = "An updated transaction could not be verified." }
    }
    private func verified<T>(_ result: VerificationResult<T>) throws -> T {
        switch result {
        case .verified(let value): return value
        case .unverified: throw PurchaseError.unverifiedTransaction
        }
    }
}
