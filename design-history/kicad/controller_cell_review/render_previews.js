// Run: osascript -l JavaScript render_review_previews.js ABSOLUTE_PROJECT_DIRECTORY
ObjC.import('PDFKit');ObjC.import('AppKit');
function run(argv) {
 if (!argv.length) throw new Error('Pass the absolute KiCad review directory');
 var root=argv[0].replace(/\/$/,'')+'/';
 for(var name of ['controller_cell_top','controller_cell_bottom']) {
  var doc=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(root+name+'.pdf'));
  if(!doc||Number(doc.pageCount)<1)throw new Error('Missing PDF '+name);
  var im=doc.pageAtIndex(0).thumbnailOfSizeForBox($.NSMakeSize(1800,1400),0);
  var rep=$.NSBitmapImageRep.imageRepWithData(im.TIFFRepresentation);
  rep.representationUsingTypeProperties(4,$.NSDictionary.dictionary).writeToFileAtomically(root+name+'.png',true);
 }
 return 'Rendered two cell review previews';
}
