"""Register 00569 and 00811 directly from land centres. All raw coordinates are unflipped."""
import numpy as np, json, csv
from pathlib import Path
from scipy.optimize import least_squares
from scipy.interpolate import RBFInterpolator
from pcb_rectify_mosaic import compute_homography as H,apply_H as project
root=Path(__file__).resolve().parents[1]
out=root/'pcb_analysis/registro29'
out.mkdir(exist_ok=True)
# Measured centres of outer annuli rather than asymmetric solder reflections.
names='SWD.3V3 SWD.DIO SWD.GND SWD.CLK UART.TX UART.RX UART.GND JTAG.3V3 JTAG.TDI JTAG.TDO JTAG.TCK JTAG.TMS JTAG.GND'.split()
f=[[602,834],[643,835],[684,836],[724,837],[603,874],[644,875],[684,876],[1236,1263],[1276,1263],[1315,1264],[1354,1264],[1393,1265],[1432,1265]]
b=[[2870,1053],[2827,1053],[2784,1053],[2740,1053],[2870,1098],[2827,1098],[2784,1098],[2183,1526],[2140,1526],[2096,1526],[2053,1526],[2009,1526],[1965,1526]]
for lab,x,y,u,v in [
('NW',101,103,3365,294),('N',1081,146,2356,303),('REF1',1425,636,1986,811),('MID',1148,1010,2281,1235),('REF2',2765,301,549,404),('E',2946,1056,260,1245),('SW',521,1567,2984,1895),('SE',2780,1573,392,1875),('S',1574,1456,1798,1751)]:
 names.append(lab);f.append([x,y]);b.append([u,v])
f,b=map(lambda z:np.asarray(z,float),(f,b))
# Inter-hole distances in rectified space, edges parallel to axes. Fix J1 first pad as datum.
grid=np.array([[0,0],[1,0],[2,0],[3,0],[0,1],[1,1],[2,1],[0,0],[1,0],[2,0],[3,0],[4,0],[5,0]])*2.54
def matrix(z):
 a,c,d,e,p,q=z
 return np.array([[a,c,0],[d,e,0],[p,q,1.]])@np.array([[1,0,-2183],[0,1,-1526],[0,0,1]])
def cost(z):
 A=matrix(z)
 v=project(A,b[:13])
 delta=np.vstack([v[:7]-v[0],v[7:]])-grid
 # Long edges on rear frame and near-square local pixel scale
 flat=[((670,486),(2280,509)),((320,1953),(1720,1950)),((2420,247),(3320,257))]
 vert=[((300,380),(310,1090)),((3390,290),(3373,1180))]
 residual=[np.diff(project(A,p)[:,axis])[0]*.14 for axis,pts in enumerate((vert,flat)) for p in pts]
 return np.r_[delta.flatten(),residual,(z[0]+z[3])*180,(z[1]-z[2])*100]
z=least_squares(cost,[-.058,0,0,.058,0,0]).x
B=np.array([[1,0,127.475],[0,1,118.604],[0,0,1]])@matrix(z)
bm=project(B,b)
F=H(f,bm)
fm=project(F,f)
if __name__=='__main__':
 print('B',z)
 for name,x,y,d in zip(names,fm,bm,np.linalg.norm(fm-bm,axis=1)):
    print(name,*np.round(x,2),*np.round(y,2),round(d,3))
 print('pitch checks',[(np.linalg.norm(np.diff(project(F,t),axis=0))/n).round(4) for t,n in [([[700,1023],[889,1025]],24),([[927,664],[1261,669]],26),([[1456,537],[1768,542]],39)]])
# Fix both faces to the SAME manufactured grid, keep non-header landmarks independent.
datum=bm[7]
offset=np.mean(np.vstack((fm[:7]-grid[:7],bm[:7]-grid[:7])),axis=0)
target=grid+np.where((np.arange(13)<7)[:,None],offset,datum)
# Local radial basis on residuals only. Add zero correction at the pin-free periphery.
def correction(x,inv=False):
    outer=np.array([[57,45],[120,45],[235,55],[235,140],[75,140],[148,80],[240,95]])
    a=np.vstack((x[:13],outer));c=np.vstack((target,outer))
    return RBFInterpolator(c if inv else a,a-c if inv else c-a,kernel='thin_plate_spline')
def aligned(face,points):
    x=project([F,B][face],points)
    return x+correction([fm,bm][face])(x)
names+=['NE_1','NE_2','SW_2']
f=np.vstack((f,[[2813,327],[2880,328],[581,1561]]))
b=np.vstack((b,[[490,430],[418,430],[2917,1893]]))
def warp(a,v,n):
    # Numerical sampling of both photographs on a survey grid at 20 samples/mm.
    from scipy.ndimage import map_coordinates
    from PIL import Image
    im=np.asarray(Image.open(root/f'repositories/frames/frame_{n:05d}.png').convert('RGB'))
    ry,rx=np.mgrid[:2161:10,:4001:10]
    xy=np.stack((rx.ravel()/20+48,ry.ravel()/20+38),axis=1)
    dx=correction(v,True)(xy)
    src=project(np.linalg.inv(a),xy+dx).reshape(*rx.shape,2)
    result=np.zeros((2160,4000,3),np.uint8)
    for lo in range(0,2160,120):
        y,x=np.mgrid[lo:lo+120,:4000]
        coords=[map_coordinates(src[:,:,j],[y/10,x/10],order=1) for j in (1,0)]
        for j in range(3):
            result[lo:lo+120,:,j]=map_coordinates(im[:,:,j],coords,order=1)
    Image.fromarray(result).save(out/('F.png' if n==569 else 'B.png'),dpi=(508,508))
if __name__=='__main__':
    A=aligned(0,f);D=aligned(1,b)
    prev=json.loads((root/'pcb_analysis/rectified/transforms.json').read_text())
    old=[project(np.array(prev[k]['H_px_to_mm']),p) for k,p in zip(('front_00569','back_00811_mirrored'),(f,b))]
    dist=lambda u,v:np.linalg.norm(u-v,axis=1)
    before=dist(*old);raw=dist(project(F,f),project(B,b));after=dist(A,D)
    with (out/'controle.csv').open('w',newline='') as file:
        w=csv.writer(file)
        w.writerow('id role fx fy bx by front_mm_x front_mm_y back_mm_x back_mm_y old_mm projective_mm final_mm'.split())
        for i,name in enumerate(names):w.writerow([name,'grid' if i<13 else 'fit' if i<22 else 'independent',*f[i],*b[i],*np.round([*A[i],*D[i],before[i],raw[i],after[i]],5)])
    assert after[:13].max()<1e-6
    for lab,e in [('old',before),('projective',raw),('corrected',after)]:
        print(lab,'RMS max / mm',[(round(float(np.sqrt(np.mean(g*g))),4),round(float(max(g)),4)) for g in [e[:13],e[13:22],e[22:]]])
    (out/'grid.json').write_text(json.dumps(dict(front=F.tolist(),back=B.tolist(),target=target.tolist(),origin=[48,38],ppm=20,correction='thin plate spline, see register29.py'),indent=2))
    warp(F,fm,569);warp(B,bm,811)
