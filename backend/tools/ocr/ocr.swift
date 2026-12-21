// On-device text recognition (Apple Vision) for scanned question papers. Free, offline, Hindi and English.
// Usage: agri-ocr page1.png page2.png ...  ->  one JSON line per image: {"file", "lines": [{t, x, y, w, h, c}]}
// x, y, w, h are fractions of the page with y from the top. Build: see README.md next to this file.
import AppKit
import Foundation
import Vision

for path in CommandLine.arguments.dropFirst() {
    var lines: [[String: Any]] = []
    if let img = NSImage(contentsOfFile: path),
       let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) {
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.recognitionLanguages = ["en-US", "hi-IN"]
        req.usesLanguageCorrection = true
        try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
        for obs in req.results ?? [] {
            guard let top = obs.topCandidates(1).first else { continue }
            let b = obs.boundingBox
            lines.append(["t": top.string, "x": b.minX, "y": 1 - b.maxY, "w": b.width, "h": b.height,
                          "c": top.confidence])
        }
    }
    let data = try! JSONSerialization.data(withJSONObject: ["file": path, "lines": lines])
    print(String(data: data, encoding: .utf8)!)
}
