"""Codec compatibility sample across local reference encoder settings. Keep refusals in the report."""
from audit44e import *
import PIL
from PIL import features
def study():
    print('Pillow',PIL.__version__,'WebP',features.version('webp'),'JPEG',features.version('jpg'))
    n=native()
    src=(prev.HERE/'pages/delta.html').read_bytes()
    artwork=Image.open(io.BytesIO(base64.b64decode(src.split(b'base64,')[1].split(b'"')[0]))).convert('RGB')
    accepted=total=0
    for size in [(90,55),(120,74),(180,110),(360,220)]:
        v=artwork.resize(size)
        expected=v.convert('RGBA').tobytes('raw','BGRA')
        for method in range(7):
            payload=encode(v,'WEBP',lossless=True,method=method)
            total+=1
            if n.run(tag('WEBP',payload))<0:
                print('UNSUPPORTED WebP',size,'method',method,'bytes',len(payload))
                continue
            assert ct.string_at(n.base+PIX,len(expected))==expected
            accepted+=1
            print('PASS WebP exact',size,'method',method,'bytes',len(payload))
    print('Lossless WebP exact',accepted,'of',total,'unsupported',total-accepted)
    for mode in ('L','RGB'):
        for optimize in (False,True):
            for sub in (0,1,2):
                payload=encode(artwork.convert(mode),'JPEG',subsampling=sub,quality=90,optimize=optimize)
                reference=Image.open(io.BytesIO(payload)).convert('RGB')
                assert n.run(tag('JPEG',payload))>0
                data=ct.string_at(n.base+PIX,len(expected))
                result=Image.frombytes('RGBA',artwork.size,data,'raw','BGRA').convert('RGB')
                diff=ImageChops.difference(result,reference)
                mae=max(ImageStat.Stat(diff).mean)
                assert mae<5
                print('PASS JPEG',mode,'optimize',optimize,'subsampling',sub,'worst channel MAE',round(mae,4))
if __name__=='__main__':study()
