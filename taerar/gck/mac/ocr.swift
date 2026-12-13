import Foundation
import Vision

// Only propose an unambiguous reading. The operator always confirms it.
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
let url = URL(fileURLWithPath: CommandLine.arguments[1])
try VNImageRequestHandler(url: url).perform([request])
let makes = Set("Audi BMW Citroen Dacia Fiat Ford Honda Hyundai Kia Lexus Mazda Mercedes Nissan Opel Peugeot Renault Seat Skoda Suzuki Tesla Toyota Volkswagen Volvo".uppercased().split(separator: " ").map(String.init))
var brands = Set<String>()
var plates = Set<String>()
for line in request.results ?? [] {
    guard let candidate = line.topCandidates(1).first, candidate.confidence >= 0.75 else { continue }
    let text = candidate.string.uppercased().folding(options: .diacriticInsensitive, locale: Locale(identifier:"pl_PL"))
    if makes.contains(text) { brands.insert(text) }
    let plate = text.replacingOccurrences(of: " ", with: "").replacingOccurrences(of: "-", with: "")
    if plate.range(of: "^[A-Z]{2,3}[0-9][A-Z0-9]{3,4}$", options: .regularExpression) != nil {
        plates.insert(plate)
    }
}
let car = ["plate": plates.count == 1 ? plates.first! : "", "brand": brands.count == 1 ? brands.first! : ""]
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: car))
