"""Native AT-SPI over a dedicated authenticated private bus stream.
Python packs static D-Bus records and relative offsets only."""
from byte_layout import imm
import struct
U=lambda x:struct.pack('<I',x&0xffffffff)
S=lambda s:U(len(s))+s.encode()+b'\0'
G=lambda s:bytes([len(s)])+s.encode()+b'\0'
def pad(b,n=8):return b+b'\0'*(-len(b)%n)
def array(items,n=4):
    b=b''
    for item in items:b=pad(b,n)+item
    return pad(U(len(b)),n)+b
def field(i,s):return bytes([i])+G('o' if i==1 else 's')+S(s)
def packet(kind,serial,fields,body):
    header=b''
    for f in fields:header=pad(header)+f
    return b'l'+bytes([kind,0,1])+U(len(body))+U(serial)+U(len(header))+pad(header)+body
ROOT='/org/a11y/atspi/accessible/root'
BUS='org.projectzero.Preferences'
REG='org.a11y.atspi.Registry'
ACC='org.a11y.atspi.Accessible'
ACT='org.a11y.atspi.Action'
PROPS='org.freedesktop.DBus.Properties'
def ref(path):return pad(S(BUS),4)+S(path)
def provider(a,svc,names):
    h,j,L=a.h,a.rel,a.label
    def go(l):j('e9',l)
    def eq(l):j('0f84',l)
    def ne(l):j('0f85',l)
    def bad():j('0f87','io')
    constants={}
    def ptr(op,b):
        if b not in constants:constants[b]='wire'+str(len(constants))
        j(op,constants[b])
    def transport(send=False):
        h('bf04000000 b9'+imm(int(send))+' 4d8b8780000000');svc(122);h('4885c0');j('0f88','io')
    L('embed');j('e8','deadline')
    msg=packet(1,99,[field(1,ROOT),field(2,'org.a11y.atspi.Socket'),field(3,'Embed'),field(6,REG),b'\x08'+G('g')+G('(so)')],ref(ROOT))
    ptr('488d35',msg);h('ba'+imm(len(msg)));transport(True);go('event')
    # Broker validates framing. Restrict to LE v1, <=4 KiB headers, <=8 KiB bodies.
    L('bus.read');j('e8','deadline');h('4d8da700000200 4c89e6 ba10000000');transport()
    h('41803c246c');ne('io')
    h('418b54240c 81fa00100000');bad()
    h('4d8d6c1410 83c207 83e2f8 4d8d741410 418b442404 3d00200000');bad()
    h('01c2 498d742410');transport()
    h('41807c240101');ne('event')
    # Zero sentinel space after message, then decode path, interface, member, sender.
    h('418b442404 498d3c06 31c0 b940000000 f3ab 498dbf000c0000 b910000000 f348ab 498d742410')
    L('header');h('4c39ee');j('0f83','route')
    h('0fb606 807e0267');eq('sig');h('807e0275');eq('uint')
    h('807e0273');eq('str');h('807e026f');ne('io')
    L('str');h('83f809');bad();h('4989b4c7000c0000 8b4604 3d00100000');bad()
    h('488d740610 4883e6f8');go('header')
    L('uint');h('4883c608');go('header')
    L('sig');h('0fb64604 488d74060d 4883e6f8');go('header')
    L('route')
    for n in (1,2,3,7):
        h('4983bf'+imm(0xc00+n*8)+'00');eq('event')
    def match(n,s,target):
        if n:h('498bb7'+imm(0xc00+n*8)+' 4883c604')
        else:h('4c89f6')
        b=S(s) if isinstance(s,str) else s
        ptr('488d3d',b);h('b9'+imm(len(b))+' f3a6');eq(target)
    paths=[ROOT]+['/org/a11y/atspi/accessible/c'+str(i) for i in range(4)]
    for i,p in enumerate(paths):match(1,p,'node'+str(i))
    match(1,'/org/a11y/atspi/cache','cache.path')
    go('unknown')
    L('cache.path');match(2,'org.a11y.atspi.Cache','cache.iface');go('unknown')
    L('cache.iface');match(3,'GetItems','cache');go('unknown')
    for i in range(5):
        L('node'+str(i));h('bb'+imm(i));go('method')
    L('method')
    for iface,group in [(ACC,'accessible'),(ACT,'action'),(PROPS,'properties'),('org.a11y.atspi.Application','application')]:
        match(2,iface,group)
    go('unknown')
    L('properties');match(3,'Set','empty');match(3,'Get','property');go('unknown')
    L('property')
    for iface,name,tag in [(ACC,'Name','name'),(ACC,'Description','description'),(ACC,'ChildCount','count'),(ACC,'Parent','parent'),(ACT,'NActions','actions')]:
        match(0,pad(S(iface),4)+S(name),tag)
    go('unknown')
    L('application');match(3,'GetApplicationBusAddress','addr');go('unknown')
    L('accessible')
    for name,tag in [('GetChildAtIndex','at'),('GetChildren','children'),('GetRole','role'),('GetRoleName','rolename'),('GetState','state'),('GetInterfaces','interfaces'),('GetIndexInParent','index'),('GetApplication','app')]:
        match(3,name,tag)
    go('unknown')
    L('action');h('85db');eq('unknown')
    match(3,'GetName','actionname');match(3,'DoAction','perform');go('unknown')
    L('perform');h('41837c240404');ne('false');h('41833e00');ne('false')
    h('8d43ff 41894728 410fbb4744');j('e8','draw');h('4d8da700000200');go('true')
    L('at');h('85db');ne('unknown');h('418b1e 83fb03');bad_at='invalidIndex';j('0f87',bad_at);h('ffc3');go('child')
    L('invalidIndex');go('unknown')
    def reply(tag,sig,body,dynamic=False,error=False):
        L(tag)
        fields=[b'\x05'+G('u')+U(0)]
        if sig:fields.append(b'\x08'+G('g')+G(sig))
        if error:fields.append(field(4,'org.freedesktop.DBus.Error.UnknownMethod'))
        prefix=packet(3 if error else 2,1,fields,body)[:len(packet(3 if error else 2,1,fields,b''))]+b'\x06'+G('s')
        ptr('488d35',prefix);h('b9'+imm(len(prefix))+' 498dbf00000300 f3a4')
        h('498bb7380c0000 4883c604 8b0e 81f9ff000000');bad()
        h('83c105 f3a4 498db700000300 4889f8 4829f0 83e810 89460c 31c0 488907 4883c707 4883e7f8')
        h('418b442408 894614 41ff87100b0000 418b87100b0000 894608')
        if body:ptr('488d35',body);h('b9'+imm(len(body))+' f3a4')
        if dynamic:h('4c8957f8')
        h('498db700000300 4889fa 4829f2');transport(True);go('event')
    def split(tag):
        L(tag);h('85db');eq(tag+'.root');go(tag+'.child')
    def variant(sig,data):return pad(G(sig),4)+data
    for tag,sig,root,child in [
        ('role','u',U(75),U(7)),('rolename','s',S('application'),S('check box')),
        ('count','v',variant('i',U(4)),variant('i',U(0))),
        ('parent','v',pad(G('(so)'))+pad(S(REG),4)+S(ROOT),pad(G('(so)'))+ref(ROOT)),
        ('interfaces','as',array([S(ACC),S('org.a11y.atspi.Application')]),array([S(ACC),S(ACT)])),
        ('children','a(so)',array([ref(p) for p in paths[1:]],8),array([],8))]:
        split(tag);reply(tag+'.root',sig,root);reply(tag+'.child',sig,child)
    for tag,sig,values in [('name','v',[variant('s',S(t)) for t in ['Preferences']+names]),('child','(so)',[ref(p) for p in paths]),('index','i',[U(i-1) for i in range(5)])]:
        L(tag)
        for i in range(5):h('83fb%02x'%i);eq(tag+str(i))
        go('unknown')
        for i,val in enumerate(values):reply(tag+str(i),sig,val)
    L('state');h('85db');eq('root.state')
    h('418b7f44 418b7728 8d53ff');svc(224);h('4989c2');go('child.state')
    reply('child.state','au',U(8)+bytes(8),True)
    reply('root.state','au',U(8)+U(0x43000100)+U(0))
    for t,s,b in [('app','(so)',ref(ROOT)),('addr','s',S('')),('actions','v',variant('i',U(1))),('description','v',variant('s',S(''))),('actionname','s',S('toggle')),('true','b',U(1)),('false','b',U(0)),('empty','',b'')]:reply(t,s,b)
    reply('cache','a((so)(so)(so)iiassusau)',array([],8))
    reply('unknown','s',S('Unsupported method'),error=True)
    # Announce only transitions. All packets stay on the isolated accessibility bus.
    L('notify');h('4883ec08')
    for i in range(4):
        for prop in ('focused','checked'):
            tag=prop+str(i)
            if prop=='focused':
                h('418b4728 418b97500b0000')
                h('83f8%02x 0f94c1 83fa%02x 0f94c2 38d1'%(i,i));eq(tag+'.done')
            else:
                h('418b4744 418b97540b0000 31c2 f7c2'+imm(1<<i));eq(tag+'.done')
                h('a9'+imm(1<<i)+' 0f95c1')
            body=pad(pad(S(prop),4)+U(0)+U(0)+pad(G('i'),4)+U(0)+U(0))
            packet_bytes=packet(4,1,[field(1,paths[i+1]),field(2,'org.a11y.atspi.Event.Object'),field(3,'StateChanged'),b'\x08'+G('g')+G('siiva{sv}')],body)
            h('0fb6c1');ptr('488d35',packet_bytes);h('498dbf00800300 b9'+imm(len(packet_bytes))+' f3a4')
            h('418987'+imm(0x38000+len(packet_bytes)-len(body)+len(pad(S(prop),4))))
            h('41ff87100b0000 418b87100b0000 41898708800300 498db700800300 ba'+imm(len(packet_bytes)));transport(True)
            L(tag+'.done')
    h('418b4728 418987500b0000 418b4744 418987540b0000 4883c408 c3')
    for b,l in constants.items():L(l);a.b.extend(b)
