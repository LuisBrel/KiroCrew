import Foundation
import PDFKit
import Vision
import CoreGraphics
import ImageIO

struct PageResult: Encodable {
    let page: Int
    let method: String
    let text: String
    let confidence: Double
    let rotation: Int
}

struct Result: Encodable {
    let ok: Bool
    let pages: [PageResult]
    let totalPages: Int
}

func recognize(_ image: CGImage) throws -> (String, Double) {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["es-ES", "en-US"]
    request.usesLanguageCorrection = true
    request.automaticallyDetectsLanguage = true
    let handler = VNImageRequestHandler(cgImage: image, options: [:])
    try handler.perform([request])
    let observations = (request.results ?? []).sorted {
        if abs($0.boundingBox.midY - $1.boundingBox.midY) > 0.015 {
            return $0.boundingBox.midY > $1.boundingBox.midY
        }
        return $0.boundingBox.minX < $1.boundingBox.minX
    }
    var lines: [String] = []
    var confidenceSum = 0.0
    var confidenceCount = 0
    for observation in observations {
        guard let candidate = observation.topCandidates(1).first else { continue }
        lines.append(candidate.string)
        confidenceSum += Double(candidate.confidence)
        confidenceCount += 1
    }
    return (lines.joined(separator: "\n"), confidenceCount > 0 ? confidenceSum / Double(confidenceCount) : 0)
}

func imageFromPDFPage(_ page: PDFPage, scale: CGFloat = 2.2) -> CGImage? {
    let box = page.bounds(for: .mediaBox)
    let targetWidth = box.width * scale
    let targetHeight = box.height * scale
    guard targetWidth.isFinite, targetHeight.isFinite, targetWidth > 0, targetHeight > 0 else { return nil }
    let maxPixels = 40_000_000.0
    let maxDimension = 10_000.0
    let targetPixels = Double(targetWidth) * Double(targetHeight)
    let factor = [
        1.0,
        sqrt(maxPixels / max(1.0, targetPixels)),
        maxDimension / Double(targetWidth),
        maxDimension / Double(targetHeight)
    ].min() ?? 1.0
    let width = max(1, Int(Double(targetWidth) * factor))
    let height = max(1, Int(Double(targetHeight) * factor))
    let colorSpace = CGColorSpaceCreateDeviceRGB()
    guard let context = CGContext(
        data: nil,
        width: width,
        height: height,
        bitsPerComponent: 8,
        bytesPerRow: 0,
        space: colorSpace,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
    ) else { return nil }
    context.setFillColor(CGColor(gray: 1, alpha: 1))
    context.fill(CGRect(x: 0, y: 0, width: width, height: height))
    context.scaleBy(x: CGFloat(width) / box.width, y: CGFloat(height) / box.height)
    page.draw(with: .mediaBox, to: context)
    return context.makeImage()
}

func imageAt(_ url: URL) -> CGImage? {
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(source, 0, nil)
}

func textIsUseful(_ text: String) -> Bool {
    let compact = text.filter { !$0.isWhitespace }
    let letters = compact.filter { $0.isLetter || $0.isNumber }
    return letters.count >= 40 && Double(letters.count) / Double(max(1, compact.count)) > 0.45
}

func emit(_ value: Result) {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.sortedKeys]
    if let data = try? encoder.encode(value), let text = String(data: data, encoding: .utf8) {
        print(text)
    } else {
        fputs("{\"ok\":false,\"pages\":[],\"totalPages\":0}\n", stderr)
        exit(1)
    }
}

let args = CommandLine.arguments
guard args.count == 4, let limit = Int(args[3]), limit >= 1, limit <= 60 else {
    fputs("invalid arguments\n", stderr)
    exit(2)
}
let url = URL(fileURLWithPath: args[1])
let mode = args[2]
var pages: [PageResult] = []
var total = 0

if mode == "pdf" {
    guard let document = PDFDocument(url: url), document.pageCount > 0 else {
        fputs("pdf unreadable\n", stderr)
        exit(3)
    }
    total = document.pageCount
    for index in 0..<min(total, limit) {
        guard let page = document.page(at: index) else { continue }
        let native = (page.string ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        if textIsUseful(native) {
            pages.append(PageResult(page: index + 1, method: "native_text", text: native, confidence: 1, rotation: page.rotation))
            continue
        }
        guard let image = imageFromPDFPage(page) else {
            pages.append(PageResult(page: index + 1, method: "failed", text: "", confidence: 0, rotation: page.rotation))
            continue
        }
        do {
            let (text, confidence) = try recognize(image)
            pages.append(PageResult(page: index + 1, method: "vision_ocr", text: text, confidence: confidence, rotation: page.rotation))
        } catch {
            pages.append(PageResult(page: index + 1, method: "failed", text: "", confidence: 0, rotation: page.rotation))
        }
    }
} else if mode == "image" {
    total = 1
    guard let image = imageAt(url) else {
        fputs("image unreadable\n", stderr)
        exit(4)
    }
    do {
        let (text, confidence) = try recognize(image)
        pages = [PageResult(page: 1, method: "vision_ocr", text: text, confidence: confidence, rotation: 0)]
    } catch {
        fputs("image ocr failed\n", stderr)
        exit(5)
    }
} else {
    fputs("unsupported mode\n", stderr)
    exit(2)
}

emit(Result(ok: pages.contains { $0.method != "failed" }, pages: pages, totalPages: total))
