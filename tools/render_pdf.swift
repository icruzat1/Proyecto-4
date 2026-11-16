// macOS-only visual QA helper. PDF generation itself is portable Python.
import Foundation
import AppKit
import PDFKit
let args = CommandLine.arguments
if args.count != 3 { fatalError("usage: render_pdf INPUT.pdf OUTPUT_DIR") }
let output = URL(fileURLWithPath: args[2], isDirectory: true)
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
guard let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else { fatalError("PDF could not be opened") }
for i in 0..<doc.pageCount {
    guard let page = doc.page(at: i) else { fatalError("Missing page") }
    let bounds = page.bounds(for: .mediaBox)
    let img = page.thumbnail(of: NSSize(width: 900, height: 900*bounds.height/bounds.width), for: .mediaBox)
    guard let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
          let png = rep.representation(using: .png, properties: [:]) else { fatalError("Cannot rasterize") }
    try png.write(to: output.appendingPathComponent(String(format: "render_%02d.png", i+1)))
}
try (doc.string ?? "").write(to: output.appendingPathComponent("extracted.txt"), atomically: true, encoding: .utf8)
print("Rendered \(doc.pageCount) pages")
