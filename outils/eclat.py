# Rend l'éclat blanc de fin de réparation (10 images, 1 seconde) pour le Stream Deck entier,
# découpé par touche en PNG transparents : icones/fonds/eclat.json
import numpy as np, io, json, base64, sys
from PIL import Image
C,L,K,G=5,3,72,25; W,H=C*K+(C-1)*G, L*K+(L-1)*G; N=10
Y,X=np.mgrid[0:H,0:W].astype(np.float32); g=np.random.default_rng(5)
P=[(g.uniform(0,W),g.uniform(0,H),g.uniform(.6,1.5),g.uniform(0,6.28),g.uniform(-.06,.10)) for _ in range(190)]
def image(i):
    t=(i+.5)/N; front=H*1.08-(H*1.35)*t                      # la lumière monte de bas en haut
    d=Y-front+10*np.sin(X/37+3*t)                            # distance sous le front
    a=np.where(d>0,np.exp(-d/48),np.exp(d/14))*.42            # voile lumineux
    a+=np.exp(-(d/9)**2)*.10
    for x,y,s,p,r in P:
        age=t-((H*1.08-y)/(H*1.35)+r)                        # chaque étincelle s'allume au passage du front
        if not 0<=age<.34: continue
        v=np.sin(np.pi*age/.34)*(.62+.38*np.sin(p+age*60))   # scintille
        yy=y-55*age; dx,dy=np.abs(X-x),np.abs(Y-yy); l=13*s
        a+=v*(np.exp(-(dx*dx+dy*dy)/(2*(2.1*s)**2))+.85*np.exp(-dx/(l*.45)-dy/(.75*s))+.85*np.exp(-dy/(l*.6)-dx/(.75*s))+.22*np.exp(-(dx*dx+dy*dy)/(2*(8*s)**2)))
    a=np.clip(a,0,1)*min(1,(N-i)/2)
    return Image.fromarray((np.round(a*63)/63*255).astype(np.uint8))
if __name__=='__main__':
    out=[];
    for i in range(N):
        im=image(i); im.save(f'/tmp/f/eclat-{i}.png'); l=[]
        for r in range(L):
            for k in range(C):
                c=im.crop((k*(K+G),r*(K+G),k*(K+G)+K,r*(K+G)+K)); b=io.BytesIO()
                Image.merge('LA',(Image.new('L',c.size,255),c)).save(b,'PNG',optimize=True); l.append(base64.b64encode(b.getvalue()).decode() if c.getbbox() else '')
        out.append(l)
    s=json.dumps({'images':out},separators=(',',':')); open(sys.argv[1]+'/eclat.json','w').write(s); print('eclat',N,len(s)//1024,'Ko')
