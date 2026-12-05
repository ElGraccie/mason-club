from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
def matrix(url):
    for tn in range(1,15):
        try:
            q=QRCode(tn,QRErrorCorrectLevel.M);q.addData(url);q.make()
            n=q.getModuleCount();return [[q.isDark(r,c) for c in range(n)] for r in range(n)]
        except Exception: continue
def svg(url,fg='#0b0a0d'):
    m=matrix(url);n=len(m)
    d=''.join(f'M{c} {r}h1v1h-1z' for r in range(n) for c in range(n) if m[r][c])
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges"><path fill="{fg}" d="{d}"/></svg>',n
if __name__=='__main__':
    import cv2,numpy as np
    for u in ['https://t.me/themasonclub','https://www.tiktok.com/@masonclub1']:
        m=matrix(u);n=len(m);s=10;img=np.full(((n+8)*s,(n+8)*s),255,np.uint8)
        for r in range(n):
            for c in range(n):
                if m[r][c]:img[(r+4)*s:(r+5)*s,(c+4)*s:(c+5)*s]=0
        print(n,cv2.QRCodeDetector().detectAndDecode(img)[0])
