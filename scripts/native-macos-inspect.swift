import AppKit
import CryptoKit
import Darwin
import Foundation
import ImageIO
import UniformTypeIdentifiers

// 读取截图的像素统计，或按实测矩形裁剪截图。
func emit(_ value: Any) throws {
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
    print(String(decoding: data, as: UTF8.self))
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(2)
}

func cropScreenshot(_ sourcePath: String, _ targetPath: String, rectangle: ArraySlice<String>) throws {
    // 按已核验的客户区像素矩形裁剪。ImageIO 写入 PNG 时不重采样。
    let coordinates = rectangle.compactMap(Int.init)
    guard coordinates.count == 4, coordinates[0] >= 0, coordinates[1] >= 0,
          coordinates[2] > 0, coordinates[3] > 0,
          let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: sourcePath) as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
          coordinates[0] <= image.width - coordinates[2],
          coordinates[1] <= image.height - coordinates[3],
          let client = image.cropping(to: CGRect(x: coordinates[0], y: coordinates[1],
                                                 width: coordinates[2], height: coordinates[3])),
          let target = CGImageDestinationCreateWithURL(URL(fileURLWithPath: targetPath) as CFURL,
                                                       UTType.png.identifier as CFString, 1, nil) else {
        fail("Cannot crop the requested client rectangle from the native screenshot")
    }
    CGImageDestinationAddImage(target, client, nil)
    guard CGImageDestinationFinalize(target) else { fail("Cannot write the client screenshot") }
    try emit(["width": client.width, "height": client.height])
}

func inspectScreenshot(_ path: String) throws {
    let imageData = try Data(contentsOf: URL(fileURLWithPath: path))
    guard let image = NSBitmapImageRep(data: imageData), let pixels = image.bitmapData else {
        fail("Native screenshot is not a readable bitmap")
    }
    var colors = Set<String>()
    var brightness: [Double] = []
    // Exclude the native title bar, including Retina scaling, so a decorated
    // but blank GPU surface cannot pass on title text or traffic-light pixels.
    for y in stride(from: 96, to: image.pixelsHigh - 24, by: 19) {
        for x in stride(from: 24, to: image.pixelsWide - 24, by: 19) {
            guard let color = image.colorAt(x: x, y: y)?.usingColorSpace(NSColorSpace.deviceRGB) else { continue }
            colors.insert("\(Int(color.redComponent * 255)),\(Int(color.greenComponent * 255)),\(Int(color.blueComponent * 255))")
            let red = Double(color.redComponent) * 0.2126
            let green = Double(color.greenComponent) * 0.7152
            let blue = Double(color.blueComponent) * 0.0722
            brightness.append(red + green + blue)
        }
    }
    let average = brightness.reduce(0, +) / Double(max(1, brightness.count))
    let deviation = sqrt(brightness.map { pow($0 - average, 2) }.reduce(0, +) / Double(max(1, brightness.count)))
    let bytes = Data(bytes: pixels, count: image.bytesPerRow * image.pixelsHigh)
    try emit([
        "width": image.pixelsWide, "height": image.pixelsHigh,
        "sampled_colors": colors.count, "brightness_standard_deviation": deviation,
        "sample_top_exclusion_pixels": 96,
        "pixel_sha256": SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined(),
    ])
}

let arguments = Array(CommandLine.arguments.dropFirst())
switch (arguments.first, arguments.count) {
case ("image", 2):
    try inspectScreenshot(arguments[1])
case ("crop", 7):
    try cropScreenshot(arguments[1], arguments[2], rectangle: arguments.dropFirst(3))
default:
    fail("Usage: native-macos-inspect image PNG | crop SOURCE TARGET X Y WIDTH HEIGHT")
}
