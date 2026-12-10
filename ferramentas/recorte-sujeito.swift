// Recorta o primeiro plano (pessoas e objetos) de uma foto, com transparência.
// Usa o framework Vision do macOS 14+; nada sai do Mac.
// Uso: recorte-sujeito entrada.(png|jpg) saida.png
import Foundation
import Vision
import CoreImage
import CoreGraphics

let a = CommandLine.arguments
guard a.count == 3, let img = CIImage(contentsOf: URL(fileURLWithPath: a[1])) else {
    print("uso: recorte-sujeito entrada saida.png"); exit(1)
}
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(ciImage: img)
do { try h.perform([req]) } catch { print("falha no Vision: \(error)"); exit(3) }
guard let r = req.results?.first, !r.allInstances.isEmpty else { print("nenhum sujeito"); exit(2) }
let buf = try r.generateMaskedImage(ofInstances: r.allInstances, from: h, croppedToInstancesExtent: false)
let ctx = CIContext()
try ctx.writePNGRepresentation(of: CIImage(cvPixelBuffer: buf), to: URL(fileURLWithPath: a[2]),
                               format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
print("ok", r.allInstances.count)
