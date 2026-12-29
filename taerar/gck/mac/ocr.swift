import Foundation
import Vision
import CoreImage
import CoreML

func recognize(_ handler: VNImageRequestHandler, _ request: VNRecognizeTextRequest) {
    do {
        try handler.perform([request])
    } catch {
        // Retry on CPU when the GPU or Neural Engine is unavailable.
        if let supported = try? request.supportedComputeStageDevices {
            for (stage, devices) in supported {
                for case .cpu(let cpu) in devices {
                    request.setComputeDevice(.cpu(cpu), for: stage)
                }
            }
        }
        do { try handler.perform([request]) }
        catch {
            FileHandle.standardError.write(Data("Vision OCR failed.\n".utf8))
            exit(1)
        }
    }
}

// Only propose an unambiguous reading. The operator always confirms it.
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
let url = URL(fileURLWithPath: CommandLine.arguments[1])
if CommandLine.arguments.dropFirst(2).first == "--regions" {
    // Match the EXIF orientation applied by the browser to the original JPEG.
    guard let image = CIImage(contentsOf: url, options: [.applyOrientationProperty: true]) else { exit(1) }
    recognize(VNImageRequestHandler(ciImage: image, orientation: .up), request)
    var regions = [[String: Any]]()
    for line in request.results ?? [] {
        guard let candidate = line.topCandidates(1).first else { continue }
        let text = candidate.string.uppercased().filter { $0.isLetter || $0.isNumber }
        let rect = line.boundingBox
        let ratio = rect.width * image.extent.width / (rect.height * image.extent.height)
        guard (4...12).contains(text.count), text.contains(where: { $0.isNumber }),
              (1.7...10).contains(ratio) else { continue }
        regions.append(["text": text, "confidence": candidate.confidence,
                        "x": rect.minX, "y": 1 - rect.maxY, "width": rect.width, "height": rect.height])
    }
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: regions))
    exit(0)
}
if CommandLine.arguments.dropFirst(2).first == "--crop" {
    let rect = CommandLine.arguments.dropFirst(3).compactMap(Double.init)
    guard rect.count == 4,
          let image = CIImage(contentsOf: url, options: [.applyOrientationProperty: true]) else { exit(1) }
    let extent = image.extent
    let crop = CGRect(x: extent.minX + rect[0] * extent.width,
                      y: extent.minY + (1 - rect[1] - rect[3]) * extent.height,
                      width: rect[2] * extent.width, height: rect[3] * extent.height)
        .integral.intersection(extent)
    guard crop.width >= 2, crop.height >= 2 else { exit(1) }
    let cropped = image.cropped(to: crop).transformed(by: CGAffineTransform(translationX: -crop.minX, y: -crop.minY))
    recognize(VNImageRequestHandler(ciImage: cropped, orientation: .up), request)
} else {
    recognize(VNImageRequestHandler(url: url), request)
}
var labels = Set<String>()
var plates = Set<String>()
for line in request.results ?? [] {
    // Badge lettering is small, so labels accept lower confidence than plates. Labels are only proposals.
    guard let candidate = line.topCandidates(1).first, candidate.confidence >= 0.5 else { continue }
    let text = candidate.string.uppercased().folding(options: .diacriticInsensitive, locale: Locale(identifier:"pl_PL"))
    labels.insert(text)
    let plate = text.replacingOccurrences(of: " ", with: "").replacingOccurrences(of: "-", with: "")
    if candidate.confidence >= 0.5,
       plate.range(of: "^[A-Z]{2,3}[0-9][A-Z0-9]{3,4}$", options: .regularExpression) != nil {
        plates.insert(plate)
    }
}
let car: [String: Any] = ["plate": plates.count == 1 ? plates.first! : "", "labels": Array(labels)]
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: car))
