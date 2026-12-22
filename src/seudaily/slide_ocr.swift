import Foundation
import Vision

// Run Vision locally, one page at a time, and preserve its reading order.
while let path = readLine() {
    try autoreleasepool {
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.recognitionLanguages = ["zh-Hans", "en-US"]
        request.usesLanguageCorrection = true
        try VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([request])
        let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
        let data = try JSONEncoder().encode(lines)
        print(String(decoding: data, as: UTF8.self))
    }
}
