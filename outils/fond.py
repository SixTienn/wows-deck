# Rend les fonds "feu", "eau" et "deux" du Stream Deck entier (5x3 touches de 72 px, 25 px d'écart),
# puis les découpe : une suite d'images JPEG par touche, dans icones/fonds/<nom>.json
import numpy as np, io, json, base64, sys
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
C,L,K,G=5,3,72,25; W,H=C*K+(C-1)*G, L*K+(L-1)*G
N,DEB=72,24                      # images de la boucle, images de l'arrivée
rng=np.random.default_rng(7); P=512
def bruit(pente,ax=1,ay=1,at=1.0):
    """bruit 3D (temps, y, x) périodique dans les trois directions"""
    f=np.fft.rfftn(rng.standard_normal((N,P,P)).astype(np.float32))
    kt=np.fft.fftfreq(N)[:,None,None]*N; ky=np.fft.fftfreq(P)[None,:,None]*P; kx=np.fft.rfftfreq(P)[None,None,:]*P
    k=np.sqrt((kx*ax)**2+(ky*ay)**2+(kt*at*4)**2); k[0,0,0]=1
    f*=np.where(k<5,0,k**-pente); n=np.fft.irfftn(f,s=(N,P,P),axes=(0,1,2)).astype(np.float32); return n/n.std()
Y,X=np.mgrid[0:H,0:W].astype(np.float32); bas=(H-Y)/H      # 0 en bas, 1 en haut
def lire(n,t,y,x): return map_coordinates(n[t%N],[y%P,x%P],order=1,mode='wrap')
fin=bruit(1.75); warp=bruit(2.6); bord=bruit(2.4)
VENT=1.15
def simuler(nb, pas=2):
    """vraie simulation de fluide : de la chaleur est injectée en bas et monte en tourbillonnant"""
    q=2; h,w=H//q+24,W//q+40; y,x=np.mgrid[0:h,0:w].astype(np.float32)
    u=np.zeros((h,w),np.float32); v=u.copy(); T=u.copy()
    ky=np.fft.fftfreq(2*h)[:,None]; kx=np.fft.rfftfreq(w)[None]; k2=ky**2+kx**2; k2[0,0]=1
    g=np.random.default_rng(11); src=np.zeros((14,w),np.float32); res=[]
    adv=lambda c,dt:map_coordinates(c,[np.clip(y-dt*(v-VENT),0,h-1),(x-dt*u)%w],order=1,mode='nearest')
    froid=fin[0][:h*2:2,:w*2:2]
    for i in range(nb*pas):
        if i%4==0:                                       # foyers qui changent sans cesse
            n=gaussian_filter(g.standard_normal(w),7,mode='wrap'); cible=np.clip(.95+n/n.std()*.38,.1,1.35)
        src+=(cible-src)*.22; T[-14:]=np.maximum(T[-14:],src*np.linspace(.5,1,14)[:,None])
        v-=.16*T; u+=.10*gaussian_filter(g.standard_normal((h,w)).astype(np.float32),5)*8*T
        om=np.gradient(u,axis=0)-np.gradient(v,axis=1); m=np.abs(om); gy,gx=np.gradient(m); l=np.sqrt(gx**2+gy**2)+1e-4
        u-=.22*(gy/l)*om; v+=.22*(gx/l)*om               # garde les petits tourbillons
        U=np.concatenate([u,u[::-1]]); V=np.concatenate([v,-v[::-1]])
        fu,fv=np.fft.rfft2(U),np.fft.rfft2(V); d=(kx*fu+ky*fv)/k2
        u=np.fft.irfft2(fu-kx*d,s=U.shape)[:h].astype(np.float32); v=np.fft.irfft2(fv-ky*d,s=U.shape)[:h].astype(np.float32)
        un,vn,T2=adv(u,1.),adv(v,1.),adv(T,1.); u,v=un*.985,vn*.985; froid=fin[(i//3)%N][(np.arange(h)*2+i*4)%P][:,np.arange(w)*2%P]; T=np.clip(T2*.991-.0088*(1+1.15*froid),0,1.4)
        if i%pas==pas-1:
            c=T[12:12+H//q,20:20+W//q]; res.append(np.asarray(Image.fromarray(c).resize((W,H),Image.BICUBIC)))
    return res
FONDU=18
sim=simuler(DEB+N+FONDU+12); arrivee=sim[:DEB]; plein=sim[DEB+12:]
def chaleur(i):
    """i<0 : arrivée ; sinon boucle, raccordée par un fondu"""
    if i<0: return arrivee[i+DEB]
    i%=N
    if i<FONDU: p=(i+1)/(FONDU+1); return plein[i]*p+plein[N+i]*(1-p)
    return plein[i]
def feu(t,force):
    v=np.clip(chaleur(t),0,1.25)*.92
    r=np.clip(v*2.6,0,1)**1.5; g=np.clip((v-.20)*1.55,0,1)**1.35; bl=np.clip((v-.72)*1.5,0,1)**1.5
    img=np.stack([r,g*.93,bl*.8],-1)
    img+=gaussian_filter(v,22)[...,None]*np.array([.30,.07,.01])          # lueur
    e=np.random.default_rng(3)
    for _ in range(40):                                                 # braises
        x0,y0,s,p,a=e.uniform(0,W),e.uniform(0,H),e.choice([1,2]),e.uniform(0,6.28),e.uniform(.4,1)
        yy=(y0-t*s*H/N)%H; xx=x0+8*np.sin(2*np.pi*t/N+p)
        img+=(np.exp(-((X-xx)**2+((Y-yy)/1.5)**2)/2.2)*force*a)[...,None]*np.array([1,.55,.15])
    return np.clip(img,0,1)
def reflets(t):
    """réseau de lumière à la surface de l'eau"""
    px,py=X/W*2*np.pi*2.3-250,Y/W*2*np.pi*2.3-250; ph=2*np.pi*t/N; i,j=px.copy(),py.copy(); c=np.ones_like(px); I=.0052
    for n,k in enumerate([-1,1,-2,1,2]):
        a=ph*k+n*1.3; i,j=px+np.cos(a-i)+np.sin(a+j), py+np.sin(a-j)+np.cos(a+i)
        c+=1/np.sqrt((px/(np.sin(i+a)/I))**2+(py/(np.cos(j+a)/I))**2+1e-9)
    return np.clip(np.abs(1.17-(c/5)**1.4)**8,0,1)
def eau(t,cover):
    """couleur et opacité ; l'eau occupe la part 'cover' de la largeur, depuis la droite"""
    ph=2*np.pi*t/N
    front=W*(1-cover)+13*np.sin(Y/31+ph)+8*np.sin(Y/13-2*ph)+9*lire(bord,t,Y,X*0+40)
    d=X-front                                 # distance derrière le front
    s=t*P/N
    c=reflets(t)
    prof=np.clip(d/260,0,1)
    houle=.5+.5*np.sin((X+.35*Y)/36+2*ph+.9*lire(warp,t,Y,X))
    base=np.stack([.02+.05*(1-prof),.24+.20*(1-prof)+.10*houle,.42+.24*(1-prof)+.14*houle],-1)
    img=base+c[...,None]*np.array([.55,.65,.62])*(.55+.45*houle)[...,None]
    m=lire(fin,t,Y,X+s)
    ec=np.exp(-np.clip(d,0,None)/11)*np.clip(.75+.45*m,0,1)+.75*np.exp(-((d-34-8*np.sin(Y/19+ph))/6)**2)*np.clip(.3+.6*m,0,1)
    img=img*(1-ec[...,None])+ec[...,None]*np.array([.93,.98,1.])
    return np.clip(img,0,1),np.clip(d/2+.5,0,1)[...,None]
def scene(t,f,c):
    img=feu(t,f) if f>0 else np.zeros((H,W,3))+np.array([.03,.03,.035])
    if c>0:
        e,a=eau(t,c)
        if f>0: e=np.clip(e+.10*np.array([1,.35,.05])*np.exp(-np.clip(X-W*(1-c),0,None)/70)[...,None],0,1)
        img=img*(1-a)+e*a
    return Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8))
def houle(t,c,amp): return c+amp*np.sin(2*np.pi*t/N)
F=1.0
def suite(nom):
    r=lambda i:(i+1)/(DEB+1); o=[]
    for i in range(DEB):                      # arrivée, qui finit juste avant l'image 0 de la boucle
        t=i-DEB; s=1-(1-r(i))**2
        o.append({'feu':(t,F*s,0),'eau':(t,0,houle(t,.29,.035)*s),'feu-deux':(t+N,F,houle(t,.29,.035)*s),'eau-deux':(t,F*s,houle(t,.29,.035))}[nom])
    for t in range(N):
        o.append({'feu':(t,F,0),'eau':(t,0,houle(t,.29,.035))}.get(nom,(t,F,houle(t,.29,.035))))
    return o
if __name__=='__main__':
    out=sys.argv[1]
    for nom in ['feu','eau','feu-deux','eau-deux']:
        ims=[]
        for t,f,c in suite(nom)[:DEB if nom=='eau-deux' else None]: ims.append(scene(t,f,c))
        for i,im in enumerate(ims): im.save(f'/tmp/f/{nom}-{i:02}.png')
        d=[]
        for im in ims:
            l=[]
            for r in range(L):
                for k in range(C):
                    b=io.BytesIO(); im.crop((k*(K+G),r*(K+G),k*(K+G)+K,r*(K+G)+K)).save(b,'JPEG',quality=74); l.append(base64.b64encode(b.getvalue()).decode())
            d.append(l)
        s=json.dumps({'debut':DEB,'images':d},separators=(',',':')); open(f'{out}/{nom}.json','w').write(s); print(nom,len(ims),len(s)//1024,'Ko')
