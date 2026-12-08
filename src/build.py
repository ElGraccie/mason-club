# Builds the site from src/template.html.
#   python3 src/build.py          -> index.html, images as separate files in assets/ (GitHub Pages)
#   python3 src/build.py single   -> index_single.html, one file with images inside
import base64,re,sys
LINKED=not (len(sys.argv)>1 and sys.argv[1]=='single')
t=open('src/template.html',encoding='utf-8').read()
def uri(f): return 'assets/'+f if LINKED else 'data:image/'+('svg+xml' if f.endswith('.svg') else 'webp')+';base64,'+base64.b64encode(open('assets/'+f,'rb').read()).decode()
A={'GR':'grain.webp','LOGO':'logo.webp','LOGOB':'logo_black.svg','CARD':'card.webp','CARDB':'card_b.webp'}
ICONS={'FAV16':'fav16.png','FAV32':'fav32.png','FAV48':'fav48.png','FAV64':'fav64.png','FAV180':'fav180.png','FAV192':'fav192.png'}
t=re.sub(r'href="__(FAV\w+)__"',lambda m:'href="'+('assets/'+ICONS[m.group(1)]+'?v=5' if LINKED else 'data:image/png;base64,'+base64.b64encode(open('assets/'+ICONS[m.group(1)],'rb').read()).decode())+'"',t)
t=re.sub(r'src="__(\w+)__"',r'data-a="\1"',t)
if LINKED:
    pre=''.join(f'<link rel="preload" as="image" href="assets/{A[k]}">' for k in ('LOGO','LOGOB'))
    # what the page may load and where it may send data (GitHub Pages cannot set headers, so it is a meta tag)
    CSP=("default-src 'self'; script-src 'self' 'unsafe-inline' https://challenges.cloudflare.com https://static.cloudflareinsights.com; "
         "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: blob:; "
         "connect-src 'self' https://api.github.com https://api.novaposhta.ua https://mason-orders.eliejahh.workers.dev https://cloudflareinsights.com https://challenges.cloudflare.com; "
         "frame-src https://challenges.cloudflare.com; object-src 'none'; base-uri 'self'; form-action 'self'; upgrade-insecure-requests")
    pre=f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'+pre
    t=t.replace('<title>',pre+'\n<title>',1)
left=re.findall(r'__[A-Z0-9]+__',t); assert not left,left
js='const A={'+','.join(f'{k}:"{uri(v)}"' for k,v in A.items())+'};\n'
assert t.count('<script>\n{\n')==1
t=t.replace('<script>\n{\n','<script>\n{\n'+js,1)
out='index.html' if LINKED else 'index_single.html'
open(out,'w',encoding='utf-8').write(t); print(out,len(t)//1024,'KB')
