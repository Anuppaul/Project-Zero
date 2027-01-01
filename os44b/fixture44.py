"""External UTF-8 fixture. The guest receives literal HTML bytes on PZFS."""
import hashlib


def river():
    raw = bytearray(b'<!doctype html>\n<html><body>\n')
    lines = []

    def row(s,tag='p',wire=None):
        lines.append((s,{'h1':1,'h2':3,'p':0}[tag]))
        raw.extend(f'<{tag}>{wire or s}</{tag}>\n'.encode())

    def cross(offset,prefix):
        # Align individual characters and tokens over packet and cache edges.
        space = offset-len(raw)-len(prefix.encode())
        assert 0 <= space < 100
        raw.extend(b' '*space)

    def reach(offset):
        observations = ['Light on the water','A ferry at dawn','ভোরের আলো','Along the river',
                        'Reeds in the wind','নদীর গান','Boats at the ghat','The tide returns']
        while len(raw)+84 < offset:
            i=len(lines)
            row(f'Entry {i+1:04d}','h2') if i%5==0 else row(observations[i%len(observations)])

    row('River journal','h1')
    row('নদীর ধারে')
    row('Morning in Bengal')
    row('ভোরের আলো')
    row('A ferry at dawn')
    for value in ['Across the water','এক দুই তিন','The river turns','আকাশ নীল','A sail goes by']:
        row(value)
    reach(2048)
    cross(2047,'<p>')
    row('বাংলা ও English')
    assert raw[2047:2050]=='ব'.encode()
    reach(4096)
    cross(4096,'<p>Sky &am')
    row('Sky & water',wire='Sky &amp; water')
    reach(32768)
    cross(32768,'<h')
    row('Halfway','h2')
    reach(65536)
    cross(65536,'<p')
    row('Evening light')
    reach(98304)
    cross(98304,'<h2>La')
    row('Last crossing','h2')
    row('শেষ পাতা')
    row('The light fades')
    row('A quiet river')
    row('End of journal')
    raw.extend(b'</body></html>\n')
    return bytes(raw),lines


if __name__=='__main__':
    raw,lines=river()
    print(len(lines),len(raw),hashlib.sha256(raw).hexdigest())
