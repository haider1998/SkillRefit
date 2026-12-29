// Join frames and sound with macOS's own encoder: encode FRAMES_DIR SOUND.wav OUT.mp4 MEGABITS
import AVFoundation
import ImageIO

let args = CommandLine.arguments, out = URL(fileURLWithPath: args[3]), fps: Int32 = 60
let frames = try FileManager.default.contentsOfDirectory(atPath: args[1]).filter { $0.hasSuffix(".jpg") }.sorted()
func load(_ name: String) -> CGImage {
    let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: args[1] + "/" + name) as CFURL, nil)!
    return CGImageSourceCreateImageAtIndex(source, 0, nil)!
}
let size = load(frames[0]), w = size.width, h = size.height
try? FileManager.default.removeItem(at: out)
let writer = try AVAssetWriter(outputURL: out, fileType: .mp4)
writer.shouldOptimizeForNetworkUse = true
let video = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: w, AVVideoHeightKey: h,
    AVVideoColorPropertiesKey: [AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2,
        AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2, AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2],
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: Int(Double(args[4])! * 1e6),
        AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel, AVVideoMaxKeyFrameIntervalKey: 120]])
let pixels = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: video, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: w, kCVPixelBufferHeightKey as String: h])
let audio = AVAssetWriterInput(mediaType: .audio, outputSettings: [AVFormatIDKey: kAudioFormatMPEG4AAC, AVSampleRateKey: 48000, AVNumberOfChannelsKey: 2, AVEncoderBitRateKey: 160000])
writer.add(video); writer.add(audio)
let sound = AVURLAsset(url: URL(fileURLWithPath: args[2]))
let reader = try AVAssetReader(asset: sound)
let track = try await sound.loadTracks(withMediaType: .audio)[0]
let samples = AVAssetReaderTrackOutput(track: track, outputSettings: [AVFormatIDKey: kAudioFormatLinearPCM])
reader.add(samples); reader.startReading()
writer.startWriting(); writer.startSession(atSourceTime: .zero)
let group = DispatchGroup(), space = CGColorSpace(name: CGColorSpace.itur_709)!
var i = 0
group.enter()
video.requestMediaDataWhenReady(on: DispatchQueue(label: "video")) {
    while video.isReadyForMoreMediaData {
        if i == frames.count { video.markAsFinished(); group.leave(); return }
        autoreleasepool {
            var buffer: CVPixelBuffer?
            CVPixelBufferPoolCreatePixelBuffer(nil, pixels.pixelBufferPool!, &buffer)
            CVPixelBufferLockBaseAddress(buffer!, [])
            let c = CGContext(data: CVPixelBufferGetBaseAddress(buffer!), width: w, height: h, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(buffer!),
                space: space, bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
            c.draw(load(frames[i]).copy(colorSpace: space)!, in: CGRect(x: 0, y: 0, width: w, height: h))
            CVPixelBufferUnlockBaseAddress(buffer!, [])
            pixels.append(buffer!, withPresentationTime: CMTime(value: CMTimeValue(i), timescale: fps))
            i += 1
        }
    }
}
group.enter()
audio.requestMediaDataWhenReady(on: DispatchQueue(label: "audio")) {
    while audio.isReadyForMoreMediaData {
        guard let s = samples.copyNextSampleBuffer() else { audio.markAsFinished(); group.leave(); return }
        audio.append(s)
    }
}
await withCheckedContinuation { done in group.notify(queue: .global()) { done.resume() } }
await writer.finishWriting()
print(writer.status == .completed ? "\(frames.count) frames, \(w)x\(h)" : "failed: \(String(describing: writer.error))")
exit(writer.status == .completed ? 0 : 1)
