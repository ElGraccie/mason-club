import base64,re
t=open('src/template.html',encoding='utf-8').read()
def uri(f): return 'data:image/webp;base64,'+base64.b64encode(open('assets/'+f,'rb').read()).decode()
A={'GR':'grain.webp','G1':'grey1.webp','G2':'grey2.webp','G3':'grey3.webp','G4':'grey4.webp','N1':'night1.webp','N2':'night2.webp','N3':'night3.webp','N4':'night4.webp','LOGO':'logo.webp','D1':'dusk1.webp','D2':'dusk2.webp','D3':'dusk3.webp','D4':'dusk4.webp'}
ICONS={'FAV32':'fav32.png','FAV64':'fav64.png','FAV180':'fav180.png'}
t=re.sub(r'href="__(FAV\w+)__"',lambda m:'href="data:image/png;base64,'+base64.b64encode(open('assets/'+ICONS[m.group(1)],'rb').read()).decode()+'"',t)
t=re.sub(r'src="__(\w+)__"',r'data-a="\1"',t)
left=re.findall(r'__[A-Z0-9]+__',t); assert not left,left
js='const A={'+','.join(f'{k}:"{uri(v)}"' for k,v in A.items())+'};\n'
assert t.count('<script>\n{\n')==1
t=t.replace('<script>\n{\n','<script>\n{\n'+js,1)
open('index.html','w',encoding='utf-8').write(t); print(len(t)//1024,'KB')
