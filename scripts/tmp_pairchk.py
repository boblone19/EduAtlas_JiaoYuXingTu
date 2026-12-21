import io,sys,re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
h=open('output/web/map3d-pair.html',encoding='utf-8').read()
for m in re.finditer(r'星点|星环|共\s*\d+', h[:20000]):
    pass
i=h.find('星系-中国小学人教版')
print(h[i-120:i+260].replace('\n',' '))
print('---- 数学/英语/语文 计数附近 ----')
for kw in ['"math"','数学 ']:
    pass
print(len(h))
