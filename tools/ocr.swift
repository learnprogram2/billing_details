import Foundation
import Vision
import AppKit
// Prints recognized lines top-to-bottom as "y<TAB>x<TAB>text" in image pixels.
for path in CommandLine.arguments.dropFirst() {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let req = VNRecognizeTextRequest()
    req.recognitionLanguages = ["zh-Hans", "en-US"]
    req.recognitionLevel = .accurate
    try? VNImageRequestHandler(cgImage: cg).perform([req])
    let h = Double(cg.height), w = Double(cg.width)
    let rows = (req.results ?? []).compactMap { o -> (Int, Int, String)? in
        guard let t = o.topCandidates(1).first?.string else { return nil }
        let b = o.boundingBox
        return (Int((1 - b.midY) * h), Int(b.minX * w), t)
    }.sorted { $0.0 == $1.0 ? $0.1 < $1.1 : $0.0 < $1.0 }
    print("== \(path)")
    for r in rows { print("\(r.0)\t\(r.1)\t\(r.2)") }
}
