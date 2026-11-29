# Builds the site from src/template.html.
#   python3 src/build.py          -> index.html, images as separate files in assets/ (GitHub Pages)
#   python3 src/build.py single   -> index_single.html, one file with images inside
import base64,re,sys
LINKED=not (len(sys.argv)>1 and sys.argv[1]=='single')
t=open('src/template.html',encoding='utf-8').read()
def uri(f): return 'assets/'+f if LINKED else 'data:image/webp;base64,'+base64.b64encode(open('assets/'+f,'rb').read()).decode()
A={'GR':'grain.webp','G1':'grey1.webp','G2':'grey2.webp','G3':'grey3.webp','G4':'grey4.webp','N1':'night1.webp','N2':'night2.webp','N3':'night3.webp','N4':'night4.webp','LOGO':'logo.webp','LOGOH':'logo_hero.webp','D1':'dusk1.webp','D2':'dusk2.webp','D3':'dusk3.webp','D4':'dusk4.webp','BB':'brandbg.webp','BBM':'brandbg_m.webp'}
ICONS={'FAV32':'fav32.png','FAV64':'fav64.png','FAV180':'fav180.png'}
t=re.sub(r'href="__(FAV\w+)__"',lambda m:'href="'+('assets/'+ICONS[m.group(1)] if LINKED else 'data:image/png;base64,'+base64.b64encode(open('assets/'+ICONS[m.group(1)],'rb').read()).decode())+'"',t)
t=re.sub(r'src="__(\w+)__"',r'data-a="\1"',t)
if LINKED:
    pre=''.join(f'<link rel="preload" as="image" href="assets/{A[k]}">' for k in ('LOGOH','G1','G2'))+'<link rel="preload" as="image" href="assets/brandbg.webp" media="(min-aspect-ratio:4/5)"><link rel="preload" as="image" href="assets/brandbg_m.webp" media="(max-aspect-ratio:4/5)">'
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
