import Foundation
import Photos

var arguments = Array(CommandLine.arguments.dropFirst())
// Launched as an app bundle through `open`, which does not pass the exit code on, so it is written to a file.
var resultFile: String?
if arguments.first == "--result", arguments.count >= 2 {
    resultFile = arguments[1]
    arguments.removeFirst(2)
}
func finish(_ code: Int32) -> Never {
    if let resultFile { try? String(code).write(toFile: resultFile, atomically: true, encoding: .utf8) }
    exit(code)
}
// --verify checks the result without changing the library.
let verify = arguments.first == "--verify"
if verify { arguments.removeFirst() }
guard arguments.count >= 2 else { finish(2) }
let albumName = "Parkownie Harmonia ORO AWF"
let authorization = DispatchSemaphore(value: 0)
PHPhotoLibrary.requestAuthorization(for: .readWrite) { _ in authorization.signal() }
guard authorization.wait(timeout: .now() + 150) == .success,
      PHPhotoLibrary.authorizationStatus(for: .readWrite) == .authorized else {
    FileHandle.standardError.write(Data("Brak pełnego dostępu do Zdjęć (status \(PHPhotoLibrary.authorizationStatus(for: .readWrite).rawValue)).\n".utf8))
    finish(3)
}

func albums(_ name: String) -> [PHAssetCollection] {
    let options = PHFetchOptions()
    options.predicate = NSPredicate(format: "title == %@", name)
    let result = PHAssetCollection.fetchAssetCollections(with: .album, subtype: .any, options: options)
    return (0..<result.count).map { result.object(at: $0) }
}

let source = albums(arguments[0])
let destination = albums(albumName)
guard source.count == 1, destination.count <= 1, arguments[0] != albumName,
      source[0].canPerform(.removeContent),
      destination.first?.canPerform(.addContent) != false else { finish(4) }
let ids = Set(arguments.dropFirst())
let options = PHFetchOptions()
options.includeHiddenAssets = true
let found = PHAsset.fetchAssets(withLocalIdentifiers: Array(ids), options: options)
let assets = (0..<found.count).map { found.object(at: $0) }
guard assets.count == ids.count else { finish(5) }

if verify {
    guard let archive = destination.first else { finish(8) }
    func members(_ result: PHFetchResult<PHAsset>) -> Set<String> {
        Set((0..<result.count).map { result.object(at: $0).localIdentifier })
    }
    let archived = members(PHAsset.fetchAssets(in: archive, options: options))
    let remaining = members(PHAsset.fetchAssets(in: source[0], options: options))
    let done = assets.allSatisfy {
        archived.contains($0.localIdentifier) && !remaining.contains($0.localIdentifier) && $0.isHidden
    }
    finish(done ? 0 : 9)
}

var requested = false
do {
    try PHPhotoLibrary.shared().performChangesAndWait {
        guard let original = PHAssetCollectionChangeRequest(for: source[0]) else { return }
        let archive: PHAssetCollectionChangeRequest
        if let existing = destination.first {
            guard let request = PHAssetCollectionChangeRequest(for: existing) else { return }
            archive = request
        } else {
            archive = PHAssetCollectionChangeRequest.creationRequestForAssetCollection(withTitle: albumName)
        }
        archive.addAssets(assets as NSArray)
        original.removeAssets(assets as NSArray)
        requested = true
        for asset in assets {
            PHAssetChangeRequest(for: asset).isHidden = true
        }
    }
} catch {
    finish(6)
}

guard requested else { finish(7) }
