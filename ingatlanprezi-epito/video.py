import cv2, numpy as np, subprocess, sys, json, os
from PIL import Image, ImageDraw, ImageFont
# Használat: video.py adat.json kepmappa W H kimenet.mp4
ADAT=json.load(open(sys.argv[1],encoding='utf-8'));KD=sys.argv[2].rstrip('/')+'/'
W,H=int(sys.argv[3]),int(sys.argv[4]);OUT=sys.argv[5];FPS=30;V=H>W
ITT=os.path.dirname(os.path.abspath(__file__))
MONT=ITT+'/LibreFranklin.ttf'
SERIF=ITT+'/Cormorant.ttf'
def mont(sz,w='Medium'):
    f=ImageFont.truetype(MONT,int(sz));f.set_variation_by_name(w);return f
def serif(sz):return ImageFont.truetype(SERIF,int(sz),layout_engine=ImageFont.Layout.RAQM)
LN=['lnum']
S=min(W,H)/1080
BRONZ=(194,155,64);BG=(0,35,73)
ease=lambda t:t*t*(3-2*t)
def cover(img,foc,z,dx=0,dy=0):
    h,w=img.shape[:2];sc=max(W/w,H/h)*z;cw,ch=W/sc,H/sc
    cx=min(max(foc[0]*w+dx*w,cw/2),w-cw/2);cy=min(max(foc[1]*h+dy*h,ch/2),h-ch/2)
    M=np.float32([[sc,0,W/2-sc*cx],[0,sc,H/2-sc*cy]])
    return cv2.warpAffine(img,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def ph(f,foc,mv):
    img=cv2.imread(KD+f+'.jpg')
    def r(t):
        # lassú, egyenletes mozgás, csak finom közelítés vagy úsztatás
        z,dx,dy={'in':(1.04+0.06*t,0,0),'out':(1.10-0.06*t,0,0),'L':(1.08,0.025-0.05*t,0),'R':(1.08,-0.025+0.05*t,0)}[mv]
        return cover(img,foc,z,dx,dy)
    return r
MK=os.path.exists(KD+'makett.jpg')
if MK:
    doll=cv2.imread(KD+'makett.jpg');doll[doll.sum(2)<70]=BG[::-1]
def r_doll(t):
    h,w=doll.shape[:2];sc=min(W/w,H/h)*((1.45 if V else 0.95)+0.06*t);M=cv2.getRotationMatrix2D((w/2,h/2),-4+8*t,sc)
    M[0,2]+=W/2-w/2;M[1,2]+=H/2-h/2
    return cv2.warpAffine(doll,M,(W,H),flags=cv2.INTER_LINEAR,borderValue=BG[::-1])
kiado=ADAT.get('tipus','Eladó').lower().startswith('kiad')
hely=ADAT['telepules']+(' '+ADAT['kerulet'] if ADAT.get('kerulet') else '')
KICK=(('KIADÓ ' if kiado else 'ELADÓ ')+ADAT.get('ingatlan','lakás').upper()+' · '+hely.upper())
FEL=ADAT.get('foto_feliratok',[])
import re as _re
NF=len([x for x in os.listdir(KD) if _re.fullmatch(r'\d\d\.jpg',x)])
rend=[int(x) for x in ADAT.get('foto_sorrend',[]) if int(x)<=NF] or list(range(1,(len(FEL) or NF)+1))
mozg=['in','R','out','R','in','L','out']
SB=[]
if ADAT.get('video_jelenetek'):
    for k,jl in enumerate(ADAT['video_jelenetek']):
        cap=(KICK,jl['c']) if k==0 else (('',jl['c']) if jl.get('c') else None)
        SB.append((ph(f"{int(jl['f']):02d}",(0.5,0.55),mozg[k%7]),cap))
else:
    volt=set();db=7 if MK else 8
    for k,n in enumerate(rend[:db]):
        c=FEL[n-1] if n-1<len(FEL) else ''
        if k==0: cap=(KICK,ADAT.get('video_cim') or ADAT['cim'])
        elif c and c not in volt and c!='Fotó': cap=('',c)
        else: cap=None
        volt.add(c);SB.append((ph(f"{n:02d}",(0.5,0.55),mozg[k%7]),cap))
if MK: SB.append((r_doll,('','3D virtuális séta')))
def m_(x):return f"{x/1e6:.1f}".rstrip('0').rstrip('.').replace('.',',')
AR=(f"{ADAT['ar']:,}".replace(',',' ')+' Ft/hó') if kiado else (m_(ADAT['ar'])+' millió Ft')
ENDK=('KIADÓ' if kiado else 'ELADÓ')+' · '+hely.upper()+(f" · {ADAT['terulet']} M²" if ADAT.get('terulet') else '')
ZENE=ITT+'/zene.wav'
DUR=5.2;XF=1.5;END=4.4
def spaced(d,xy,txt,f,fill,sp):
    x,y=xy
    for ch in txt:
        d.text((x,y),ch,font=f,fill=fill,anchor='ls');x+=d.textlength(ch,font=f)+sp
def tlen(d,txt,f,sp):return sum(d.textlength(c,font=f)+sp for c in txt)-sp
def cap_layer(c):
    L=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(L)
    k,t=c;x=int(W*0.08);y=int(H*(0.86 if V else 0.84))
    big=bool(k)
    ft=serif((92 if V else 84)*S if big else (54 if V else 50)*S)
    tw=d.textlength(t,font=ft,features=LN)
    if tw>W*0.84: ft=serif(ft.size*W*0.84/tw)
    d.text((x,y),t,font=ft,fill=(255,255,255,255),anchor='ls',features=LN)
    if k:
        fk=mont(24*S,'SemiBold');spaced(d,(x,y-ft.size*1.05),k,fk,BRONZ+(255,),6*S)
    A=np.array(L);sh=cv2.GaussianBlur(A[...,3],(0,0),10*S).astype(np.float32)/255*0.55
    return A,sh
grad=np.zeros((H,W),np.float32);g=np.clip(np.linspace(-0.5,1,H),0,1)**1.5*0.74;grad[:]=g[:,None]
def comp(fr,lay,tt,D):
    f=fr.astype(np.float32)
    if lay is not None:
        # lassú áttűnés be és ki, mozgás nélkül
        u=ease(min(1,max(0,(tt-0.4)/0.8)))*ease(min(1,max(0,(D-tt-0.7)/1.0)))
        lay,sh=lay;a=(lay[...,3:4].astype(np.float32)/255)*u
        f=f*(1-grad[...,None]*u)*(1-sh[...,None]*u)
        f=f*(1-a)+lay[...,:3][...,::-1].astype(np.float32)*a
    return f.astype(np.uint8)
def grade(fr):
    lut=np.clip((np.arange(256)/255)**0.97*255,0,255).astype(np.uint8);return cv2.LUT(fr,lut)
def endcard(tt):
    L=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(L);cx=W//2;cy=H//2
    def c(u,base=(255,255,255)):return tuple(int(BG[i]+(base[i]-BG[i])*u) for i in range(3))
    u1=ease(min(1,max(0,(tt-0.3)/1.2)));u2=ease(min(1,max(0,(tt-0.8)/1.2)));u3=ease(min(1,max(0,(tt-1.4)/1.2)))
    fk=mont(24*S,'SemiBold');k=ENDK;sp=6*S
    spaced(d,(cx-tlen(d,k,fk,sp)/2,cy-120*S),k,fk,c(u1,BRONZ),sp)
    d.text((cx,cy+10*S),AR,font=serif((128 if V else 136)*S),fill=c(u2),anchor='mm',features=LN)
    d.line((cx-40*S,cy+92*S,cx+40*S,cy+92*S),fill=c(u3,BRONZ),width=max(1,int(2*S)))
    d.text((cx,cy+150*S),'Járja be online, 3D-ben',font=serif(46*S),fill=c(u3*0.9),anchor='mm',features=LN)
    return cv2.cvtColor(np.array(L),cv2.COLOR_RGB2BGR)
lays=[cap_layer(c) if c else None for _,c in SB]
DURS=[6.0]+[DUR]*(len(SB)-1);starts=[];s_=0
for d_ in DURS:starts.append(s_);s_+=d_-XF
endst=s_
tot=endst+END;nf=int(tot*FPS)
af=f'afade=t=in:d=1.0,afade=t=out:st={tot-2.5:.2f}:d=2.5'
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',ZENE,'-af',af+',apad','-t',f'{tot:.2f}','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',OUT],stdin=subprocess.PIPE)
for i in range(nf):
    T=i/FPS;fr=None
    for j,(r,_) in enumerate(SB):
        st=starts[j]
        D=DURS[j]
        if st<=T<st+D:
            tt=T-st;img=comp(grade(r(tt/D)),lays[j],tt,D)
            a=ease(min(1,tt/XF)) if j>0 else 1
            fr=img if fr is None else cv2.addWeighted(img,a,fr,1-a,0)
    if T>=endst:
        e=endcard(T-endst);a=ease(min(1,(T-endst)/XF))
        fr=e if fr is None else cv2.addWeighted(e,a,fr,1-a,0)
    if T<1.0: fr=(fr*ease(T/1.0)).astype(np.uint8)
    p.stdin.write(fr.tobytes())
p.stdin.close();p.wait();print(OUT,round(tot,1))
