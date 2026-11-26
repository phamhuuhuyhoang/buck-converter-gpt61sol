// Native PDFKit preview of controller sheet after the value-only feedback ECO.
ObjC.import('PDFKit');ObjC.import('AppKit');
function run(argv){
 var doc=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0]));
 if(!doc||Number(doc.pageCount)!==5)throw new Error('Expected five schematic pages');
 var im=doc.pageAtIndex(1).thumbnailOfSizeForBox($.NSMakeSize(2400,1800),0);
 var rep=$.NSBitmapImageRep.imageRepWithData(im.TIFFRepresentation);
 rep.representationUsingTypeProperties(4,$.NSDictionary.dictionary).writeToFileAtomically(argv[1],true);
 return 'Rendered controller sheet; five-page PDF confirmed';
}
