// Subject cut-out with Apple Vision via JXA (macOS 14+): osascript -l JavaScript tools/cutout.js in.png out.png
ObjC.import('Vision'); ObjC.import('CoreImage'); ObjC.import('AppKit');
function run(argv) {
  const img = $.CIImage.imageWithContentsOfURL($.NSURL.fileURLWithPath(argv[0]));
  const req = $.VNGenerateForegroundInstanceMaskRequest.alloc.init;
  const h = $.VNImageRequestHandler.alloc.initWithCIImageOptions(img, $({}));
  const err = Ref();
  if (!h.performRequestsError($([req]), err)) return 'perform failed';
  const res = req.results; if (!res || res.count === 0) return 'no subject';
  const r = res.objectAtIndex(0);
  const buf = r.generateMaskedImageOfInstancesFromRequestHandlerCroppedToInstancesExtentError(r.allInstances, h, false, err);
  const out = $.CIImage.imageWithCVPixelBuffer(buf);
  const ctx = $.CIContext.context;
  const cs = $.CGColorSpaceCreateDeviceRGB();
  const ok = ctx.writePNGRepresentationOfImageToURLFormatColorSpaceOptionsError(out, $.NSURL.fileURLWithPath(argv[1]), $.kCIFormatRGBA8, cs, $({}), err);
  return ok ? 'ok ' + r.allInstances.count + ' instances' : 'write failed';
}
