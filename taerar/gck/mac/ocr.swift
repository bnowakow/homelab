import Foundation
import Vision

// Only propose an unambiguous reading. The operator always confirms it.
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
let url = URL(fileURLWithPath: CommandLine.arguments[1])
try VNImageRequestHandler(url: url).perform([request])
var labels = Set<String>()
var plates = Set<String>()
for line in request.results ?? [] {
    guard let candidate = line.topCandidates(1).first, candidate.confidence >= 0.75 else { continue }
    let text = candidate.string.uppercased().folding(options: .diacriticInsensitive, locale: Locale(identifier:"pl_PL"))
    labels.insert(text)
    let plate = text.replacingOccurrences(of: " ", with: "").replacingOccurrences(of: "-", with: "")
    if plate.range(of: "^[A-Z]{2,3}[0-9][A-Z0-9]{3,4}$", options: .regularExpression) != nil {
        plates.insert(plate)
    }
}
let car: [String: Any] = ["plate": plates.count == 1 ? plates.first! : "", "labels": Array(labels)]
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: car))
