#!/usr/bin/env python3
"""Original Golden Passage themes and synthetic PAL APU audition cartridge.
Not the game's music-driver format. No commercial ROM or assets required.
"""
import argparse
from pathlib import Path

CLOCK = 1662607
# Eight eighth-notes per bar. '-' is rest. Original melody, no sampled music.
MELODY = (
    'C5 E5 G5 A5 G5 E5 D5 G5',
    'F5 A5 C6 A5 G5 F5 E5 D5',
    'E5 G5 B5 G5 A5 G5 E5 C5',
    'D5 F5 A5 F5 G5 B5 A5 G5',
    'C6 G5 E5 G5 A5 C6 B5 A5',
    'F5 A5 D6 C6 A5 F5 E5 D5',
    'E5 G5 C6 B5 A5 G5 E5 D5',
    'G5 A5 B5 D6 C6 G5 E5 -',
)
CHORDS = ('C','F','Am','G','Am','Dm','C','G')
TRIADS = {'C':(48,52,55),'F':(41,45,48),'Am':(45,48,52),'G':(43,47,50),'Dm':(50,53,57)}
PITCH = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
TRACKS = {'bakery':(12,0,False),'airship':(14,2,False),'final_boss':(9,0,True)}

def midi(note):
    return None if note=='-' else 12*(int(note[-1])+1)+PITCH[note[0]]

def period(note, divisor):
    if note is None: return 0
    n=round(CLOCK/(divisor*440*2**((note-69)/12))-1)
    if not 8<=n<=2047: raise ValueError('APU pitch out of range')
    return n

def score(name):
    ticks, shift, minor=TRACKS[name]
    result=[]
    for repeat in range(2):
        for bar,(line,chord) in enumerate(zip(MELODY,CHORDS)):
            root,third,fifth=TRIADS[chord]
            for i,token in enumerate(line.split()):
                lead=midi(token)
                if lead is not None:
                    if minor and lead%12 in (4,9,11): lead-=1
                    lead+=shift
                    if repeat and name=='airship' and i in (0,4): lead+=12
                bass=(root,root,fifth,root,third,root,fifth,root)[i]+shift-12
                # The lower pulse is an off-beat broken-chord accompaniment.
                harmony=(root+12,third+12,fifth+12,third+12)[(i//2)%4]+shift if i%2 else None
                if minor and harmony is not None and harmony%12 in (4,9,11): harmony-=1
                if name=='final_boss' and i%2==0: harmony=root+12
                if minor and bass%12 in (4,9,11): bass-=1
                drum=(8 if i in (0,4) else 5 if i in (2,6) else 2 if name=='final_boss' else 0)
                p1,p2,tri=period(lead,16),period(harmony,16),period(bass,32)
                result.append((0xb0+(11 if lead is not None else 0),p1&255,0xf8|(p1>>8),
                    0x70+(5 if harmony is not None else 0),p2&255,0xf8|(p2>>8),
                    tri&255,0xf8|(tri>>8),0x30+drum,0x04 if i in (0,4) else 0x0b,0xf8))
    assert len(result)==128
    return ticks,result

REGS=(0x4000,0x4002,0x4003,0x4004,0x4006,0x4007,0x400a,0x400b,0x400c,0x400e,0x400f)

def cartridge(name):
    ticks,rows=score(name)
    code=bytearray(); labels={}; fix=[]
    def emit(*v): code.extend(v)
    def label(n): labels[n]=0xc000+len(code)
    def sta(reg,value): emit(0xa9,value,0x8d,reg&255,reg>>8)
    def branch(op,target): emit(op,0);fix.append((len(code)-1,target,'rel'))
    def jump(target): emit(0x4c,0,0);fix.append((len(code)-2,target,'abs'))
    emit(0x78,0xd8,0xa2,0xff,0x9a)
    for reg,val in ((0x2000,0),(0x2001,0),(0x4017,0xc0),(0x4010,0),(0x4015,0x0f),(0x4001,0),(0x4005,0),(0x4008,0xff)):
        sta(reg,val)
    emit(0xa9,0,0x85,0,0x85,1,0x85,2,0xa2,0)
    for warm in ('warm1','warm2'):
        label(warm);emit(0x2c,0x02,0x20);branch(0x10,warm)
    sta(0x2000,0x80)
    label('step');emit(0x86,0)
    for i,reg in enumerate(REGS):
        addr=0xc200+i*128
        emit(0xbd,addr&255,addr>>8,0x8d,reg&255,reg>>8)
    emit(0xa0,ticks)
    label('wait');emit(0xa5,2);branch(0xf0,'wait');emit(0xc6,2)
    emit(0xc0,ticks-1);branch(0xd0,'gate');sta(0x400c,0x30)
    label('gate');emit(0xc0,2);branch(0xd0,'count');sta(0x4000,0xb0);sta(0x4004,0x70)
    label('count');emit(0x88);branch(0xd0,'wait');emit(0xe8,0xe0,128);branch(0xf0,'loop');jump('step')
    label('loop');emit(0xe6,1,0xa2,0);jump('step')
    label('nmi');emit(0xe6,2,0x40)
    for pos,target,kind in fix:
        dest=labels[target]
        if kind=='rel':
            d=dest-(0xc000+pos+1)
            if not -128<=d<=127: raise ValueError('Branch range')
            code[pos]=d&255
        else: code[pos:pos+2]=dest.to_bytes(2,'little')
    if len(code)>0x200: raise ValueError('Code overlaps data')
    prg=bytearray([0xea])*32768
    prg[0x4000:0x4000+len(code)]=code
    for i in range(len(REGS)):
        prg[0x4200+i*128:0x4200+(i+1)*128]=bytes(row[i] for row in rows)
    prg[-6:]=labels['nmi'].to_bytes(2,'little')+bytes.fromhex('00 c0 00 c0')
    return b'NES\x1a'+bytes([2,1,0,0,0,1,0,0,0,0,0,0])+prg+bytes(8192)

def self_test():
    for name in TRACKS:
        ticks,rows=score(name)
        assert len(rows)==128 and all(len(r)==len(REGS) and all(0<=v<=255 for v in r) for r in rows)
        assert len(cartridge(name))==40976
    assert len({cartridge(name) for name in TRACKS})==len(TRACKS)
    print('PASS: three original arrangements, register bounds, synthetic ROM size')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true');p.add_argument('--track',choices=TRACKS);p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.self_test:self_test()
    else:
        if not a.track or not a.out or a.out.suffix!='.nes':p.error('Need --track and new .nes --out')
        with a.out.open('xb') as f:f.write(cartridge(a.track))
