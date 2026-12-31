"""External equipment for a private R38 VM. The guest is entirely native."""
from lab38 import *
from pathlib import Path
import media37,argparse

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','check','run'])
    parser.add_argument('directory',type=Path)
    parser.add_argument('--speakers',action='store_true',help='send QEMU playback to the default ALSA output')
    args=parser.parse_args()
    base=args.directory.absolute()
    if args.action=='prepare':
        with patch.object(w,'image',driver.image):
            media37.provision(base)
        with (base/'nv.img').open('xb') as out:out.write(fixture38())
        audio_fixture(base)
        print('R38 lab provisioned',t.sha(fixture38()))
        return
    assert (base/'nv.img').stat().st_size==8388608
    # No host microphone. Default interactive output goes to a raw file.
    # Input is the lab waveform even when speaker output is explicitly chosen.
    probe=args.action=='check'
    devices='uans' if probe else 'uls'
    def custom(directory,kind,ro=False):
        options=hardware(directory,kind,ro)
        if args.speakers and not probe:
            i=options.index('-audiodev')+1
            options[i]=options[i].replace('out.dev=zero38','out.dev=default')
        return options
    with patch.object(media37,'H',HERE),patch.object(sys.modules['lab38'],'hardware',custom),equipment(base,devices):
        media37.run(base,probe)
if __name__=='__main__':main()
