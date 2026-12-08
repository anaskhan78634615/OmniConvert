from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image, ImageOps
import io, json, zipfile, tempfile, pathlib, subprocess, shutil
import fitz
app=FastAPI()
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
LIMIT=50*1024*1024
Image.MAX_IMAGE_PIXELS=40_000_000
@app.get('/health')
def health(): return {'status':'ok'}
def pack(items):
    if len(items)==1: return items[0]
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        for i,(n,d) in enumerate(items): z.writestr(f'{i+1}_{n}',d)
    return 'results.zip',b.getvalue()
def pages(s,n):
    out=[]
    for p in (s or f'1-{n}').split(','):
        a,*b=p.strip().split('-'); out.extend(range(int(a)-1,int(b[0]) if b else int(a)))
    if not out or any(i<0 or i>=n for i in out): raise ValueError('Invalid page range')
    return out
def image_tool(data,tool,o):
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))); im.load()
    if tool=='background':
        from rembg import remove
        im=remove(im).convert('RGBA')
    if tool=='crop': im=im.crop(tuple(int(o[k]) for k in ('left','top','right','bottom')))
    if tool=='rotate':
        im=im.rotate(-int(o.get('angle',90)),expand=True)
        if o.get('flip'): im=ImageOps.mirror(im)
    if tool=='resize':
        w,h=int(o['width']),int(o['height']); dpi=float(o.get('dpi',300)); unit=o.get('unit','px'); factor={'px':1,'cm':dpi/2.54,'mm':dpi/25.4,'in':dpi}[unit]; w,h=round(w*factor),round(h*factor)
        if min(w,h)<1 or w*h>40_000_000: raise ValueError('Invalid or excessive dimensions')
        im=ImageOps.contain(im,(w,h)) if o.get('keep') else im.resize((w,h),Image.Resampling.LANCZOS)
    if o.get('background') and tool=='background':
        bg=Image.new('RGBA',im.size,o['background']); bg.alpha_composite(im); im=bg
    fmt=o.get('format','PNG').upper(); fmt={'JPG':'JPEG'}.get(fmt,fmt)
    if fmt not in ['PNG','JPEG','WEBP','BMP','TIFF','ICO']: raise ValueError('Unsupported format')
    if fmt=='JPEG':
        bg=Image.new('RGB',im.size,'white'); rgba=im.convert('RGBA'); bg.paste(rgba,mask=rgba.getchannel('A')); im=bg
    q=int(o.get('quality',90)); target=int(float(o.get('target') or 0)*1024)
    while True:
        b=io.BytesIO(); im.save(b,format=fmt,quality=q,optimize=True,dpi=(float(o.get('dpi',300)),)*2,**({'sizes':[im.size]} if fmt=='ICO' else {})); result=b.getvalue()
        if not target or len(result)<=target: break
        if fmt not in ('JPEG','WEBP') or q<=10: raise ValueError('Target size not achievable; choose JPEG/WebP or smaller dimensions')
        q=max(10,q-5)
    return 'image.'+{'JPEG':'jpg','TIFF':'tiff'}.get(fmt,fmt.lower()),result
@app.post('/process/{tool}')
def process(tool:str, files:list[UploadFile]=File(...), options:str=Form('{}')):
    try:
        o=json.loads(options); ds=[f.file.read(LIMIT+1) for f in files]
        if len(ds)>20 or sum(map(len,ds))>LIMIT: raise ValueError('Maximum 20 files and 50 MB total')
        items=[]
        if tool in ['resize','convert','compress-image','background','crop','rotate']:
            items=[image_tool(d,tool,o) for d in ds]
        elif tool=='image-pdf':
            out=fitz.open()
            for d in ds:
                im=Image.open(io.BytesIO(d)).convert('RGB'); b=io.BytesIO(); im.save(b,'PNG'); p=out.new_page(width=im.width,height=im.height); p.insert_image(p.rect,stream=b.getvalue())
            items=[('images.pdf',out.tobytes(deflate=True))]
        elif tool=='merge':
            out=fitz.open()
            for d in ds:
                with fitz.open(stream=d,filetype='pdf') as doc: out.insert_pdf(doc)
            items=[('merged.pdf',out.tobytes())]
        elif tool in ['pdf-word','word-pdf']:
            for d in ds:
                with tempfile.TemporaryDirectory() as td:
                    p=pathlib.Path(td); src=p/('input.pdf' if tool=='pdf-word' else 'input.docx'); src.write_bytes(d)
                    if tool=='pdf-word':
                        from pdf2docx import Converter
                        cv=Converter(str(src))
                        try: cv.convert(str(p/'output.docx'))
                        finally: cv.close()
                        items.append(('output.docx',(p/'output.docx').read_bytes()))
                    else:
                        exe=shutil.which('soffice') or shutil.which('libreoffice')
                        if not exe: raise ValueError('Install LibreOffice and add soffice to PATH')
                        subprocess.run([exe,'-env:UserInstallation='+ (p/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',td,str(src)],check=True,timeout=120,capture_output=True)
                        items.append(('output.pdf',(p/'input.pdf').read_bytes()))
        else:
            for d in ds:
                with fitz.open(stream=d,filetype='pdf') as doc:
                    if doc.is_encrypted: raise ValueError('Encrypted PDF unsupported')
                    if tool=='compress-pdf':
                        level=o.get('level','medium')
                        if level!='low' and hasattr(doc,'rewrite_images'): doc.rewrite_images(dpi_threshold=150 if level=='high' else 220,dpi_target=96 if level=='high' else 150,quality=55 if level=='high' else 75)
                        result=doc.tobytes(garbage=4,deflate=True,use_objstms=1); items.append(('compressed.pdf',result if len(result)<len(d) else d))
                    elif tool in ['split','organize','rotate-pdf']:
                        ids=pages(o.get('pages'),len(doc)); out=fitz.open()
                        for i in ids:
                            if tool=='split':
                                one=fitz.open(); one.insert_pdf(doc,from_page=i,to_page=i); items.append((f'page-{i+1}.pdf',one.tobytes())); one.close()
                            else: out.insert_pdf(doc,from_page=i,to_page=i)
                        if tool=='rotate-pdf':
                            for p in out: p.set_rotation((p.rotation+int(o.get('angle',90)))%360)
                        if tool!='split': items.append(('output.pdf',out.tobytes()))
                        out.close()
                    elif tool=='pdf-image':
                        for i in pages(o.get('pages'),len(doc)): items.append((f'page-{i+1}.jpg',doc[i].get_pixmap(dpi=150).tobytes('jpeg')))
                    elif tool=='ocr':
                        import pytesseract
                        txt=[]
                        for p in doc:
                            t=p.get_text(); pix=p.get_pixmap(dpi=200); txt.append(t if t.strip() else pytesseract.image_to_string(Image.open(io.BytesIO(pix.tobytes('png')))))
                        items.append(('text.txt','\n\n'.join(txt).encode()))
                    else: raise ValueError('Unknown tool')
        name,data=pack(items); return Response(data,media_type='application/octet-stream',headers={'Content-Disposition':f'attachment; filename="{name}"','Access-Control-Expose-Headers':'Content-Disposition'})
    except Exception as e: raise HTTPException(400,str(e))
