"""저장을 바로 알기: `python 예시판.py 판.html`을 뒤에서 돌리면, 채팅에서 저장을 눌렀을 때 그 글이 출력된다. 채팅에서 안 되면 `--브라우저`를 붙인다.
글을 쓰는 동안 예시가 계속 보이는 고르기 판.
쓰는 법: from 예시판 import 만들기
만들기('저장할.html', '제목', [dict(이름='', 설명='', 그림='<img src="...">나 HTML', 추천=True, 좋은점='', 아쉬운점=''), ...])
"""
from html import escape as e
from time import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from secrets import token_hex
from tkinter import Tk, TclError
import re, sys, webbrowser

CSS = '''*{box-sizing:border-box}body{margin:0;font:17px/1.55 var(--font-sans,"Malgun Gothic",sans-serif);background:var(--background,#fff);color:var(--foreground,#171717)}
article{border-top:1px solid var(--border,#ddd);padding:14px 0}p{margin:6px 0}[hidden]{display:none!important}
button{font:inherit;min-height:48px;border-radius:var(--radius,8px);border:1px solid var(--border,#bbb);background:var(--secondary,#f3f3f3);color:var(--secondary-foreground,#171717);padding:8px 18px;cursor:pointer}
button:focus-visible,textarea:focus-visible{outline:3px solid var(--ring,#2563eb);outline-offset:2px}
.pick{display:flex;gap:12px;width:100%;text-align:left;padding:12px}.pick small{display:block;font-size:16px}
.pick i{flex:0 0 30px;height:30px;border:2px solid currentColor;border-radius:6px;font:bold 22px/26px sans-serif;text-align:center}
.pick[aria-checked=true]{outline:3px solid var(--ring,#2563eb)}.pick[aria-checked=true] i:after{content:"✓"}
em{font-style:normal;font-size:14px;border-radius:99px;padding:2px 10px;background:var(--primary,#171717);color:var(--primary-foreground,#fff)}
.pic{margin:10px 0;padding:16px;background:var(--muted,#f3f3f3);border-radius:var(--radius,8px);max-height:300px;overflow:auto}.pic.on{max-height:none;zoom:1.35}
.pic img{display:block;max-width:100%;max-height:268px;margin:auto}.pic.on img{max-height:none;width:100%}
textarea{display:block;width:100%;min-height:56px;font:inherit;padding:10px;margin:6px 0 10px;background:var(--background,#fff);color:inherit;border:1px solid var(--input,#bbb);border-radius:var(--radius,8px)}
#thumbs{display:flex;flex-wrap:wrap;gap:10px}#thumbs figure{margin:0;width:200px;max-width:46%}#thumbs .pic{zoom:.5;max-height:260px;margin:0;overflow:hidden}
#save{background:var(--primary,#171717);color:var(--primary-foreground,#fff)}'''

JS = '''const $=i=>document.getElementById(i),A=[...document.querySelectorAll('article[data-n]')],q=(a,s)=>a.querySelector(s);
const on=a=>q(a,'.pick').getAttribute('aria-checked')==='true',memo=a=>q(a,'textarea').value.trim().replace(/\\s+/g,' ');
const line=()=>A.filter(a=>on(a)||memo(a)).map(a=>a.dataset.n+'번 '+a.dataset.t+(on(a)?'':' (안 고름)')+(memo(a)?' - '+memo(a):'')).join(', ');
function draw(){$('mine').textContent=line()||'아직 없음';$('res').hidden=true;$('thumbs').replaceChildren(...A.filter(on).map(a=>{
 const f=document.createElement('figure'),c=q(a,'.pic').cloneNode(true),t=document.createElement('figcaption');c.classList.remove('on');t.textContent=a.dataset.n+'번';f.append(t,c);return f}))}
A.forEach(a=>{q(a,'.pick').onclick=()=>{q(a,'.pick').setAttribute('aria-checked',!on(a));draw()};q(a,'textarea').oninput=draw;
 q(a,'.zoom').onclick=ev=>{ev.target.textContent=q(a,'.pic').classList.toggle('on')?'작게 보기':'크게 보기'}});
$('cancel').onclick=()=>{A.forEach(a=>{q(a,'.pick').setAttribute('aria-checked','false');q(a,'textarea').value=''});$('memo').value='';draw()};
$('save').onclick=async()=>{const m=$('memo').value.trim().replace(/\\s+/g,' '),o=$('out');const no=A.filter(a=>!on(a)).map(a=>a.dataset.n+'번').join(', ');o.value=MARK+' '+document.title+': '+(line()||'고른 것 없음')+(no?'. 안 고른 것: '+no:'')+(m?'. 의견: '+m:'');
 $('res').hidden=false;o.hidden=false;o.focus();o.select();let ok=false;try{ok=document.execCommand('copy')}catch(x){}if(!ok)try{await navigator.clipboard.writeText(o.value);ok=true}catch(x){}
 if(location.protocol==='http:'){try{if((await fetch(location.href,{method:'POST',body:o.value})).ok){o.hidden=true;$('msg').textContent='보냈어요.'+(ok?' 복사도 됐어요.':'')+' 채팅으로 돌아가시면 대답이 있어요.';return}}catch(x){}}
 $('msg').textContent=/Android|iPhone|iPad/.test(navigator.userAgent)?(ok?'복사도 됐어요. ':'')+'휴대폰에서는 채팅 칸에 붙여넣어 보내 주세요.':ok?'복사도 됐어요. 잠시 기다리면 제가 바로 알아봐요. 대답이 없으면 채팅 칸에 붙여넣어 주세요.':'복사가 막혔어요. 아래 글을 직접 복사해 채팅 칸에 보내 주세요.'};'''

def 만들기(파일, 제목, 예시들):
    표 = '[예시판 %s]' % token_hex(3)
    h = f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(제목)}</title><style>{CSS}</style></head><body><p>여러 개를 함께 고를 수 있어요. 다시 누르면 취소돼요.</p>'
    for n, x in enumerate(예시들, 1):
        t = e(x['이름'], quote=True)
        h += (f'<article data-n="{n}" data-t="{t}"><button class="pick" role="checkbox" aria-checked="false"><i></i><span><b>{n}. {t}</b>{" <em>추천</em>" if x.get("추천") else ""}<small>{e(x.get("설명",""))}</small></span></button>'
              + ''.join(f'<p><b>{k}</b> {e(x[v])}</p>' for k, v in (('좋은 점', '좋은점'), ('아쉬운 점', '아쉬운점')) if x.get(v))
              + f'<div class="pic">{x["그림"]}</div><label>{n}번을 보면서 의견 쓰기<textarea></textarea></label><button class="zoom">크게 보기</button></article>')
    h += ('<article><p><b>내가 고른 것:</b> <span id="mine" aria-live="polite">아직 없음</span></p><div id="thumbs"></div><label>전체 의견<textarea id="memo"></textarea></label>'
          '<button id="save">이대로 저장</button> <button id="cancel">취소</button><div id="res" hidden><p id="msg" role="status"></p><textarea id="out" readonly aria-label="복사할 글"></textarea></div></article>'
          f'<script>const MARK="{표}";{JS}</script></body></html>')
    open(파일, 'w', encoding='utf-8').write(h)

def 열기(파일, 초=7100, 띄우기=None):
    """"이대로 저장"을 누르면 온 글을 출력하고 끝낸다. 채팅 속 판은 복사한 글(이 판의 표로 시작하는 것만)을, 띄우기를 주면 브라우저에서 보낸 글을 받는다."""
    표 = re.search(r'const MARK="(.+?)"', open(파일, encoding='utf-8').read()).group(1)
    창 = Tk(); 창.withdraw()
    길, 받음 = '/' + token_hex(8), []
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def 답(self, code, body=b''):
            self.send_response(code); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            self.답(200, open(파일, 'rb').read()) if self.path == 길 else self.답(404)
        def do_POST(self):
            if self.path != 길: return self.답(404)
            받음.append(self.rfile.read(min(int(self.headers['Content-Length']), 20000)).decode('utf-8')); self.답(200)
    with HTTPServer(('127.0.0.1', 0), H) as 서버:
        서버.timeout = 1
        if 띄우기: 띄우기(f'http://127.0.0.1:{서버.server_port}{길}')
        끝 = time() + 초
        while not 받음 and time() < 끝:
            서버.handle_request()
            try: t = 창.clipboard_get()
            except TclError: continue
            if t.startswith(표): 받음.append(t)
    print(받음[0] if 받음 else '기다리는 시간이 끝났어요', flush=True)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    열기(sys.argv[1], 띄우기=webbrowser.open if '--브라우저' in sys.argv else None)
