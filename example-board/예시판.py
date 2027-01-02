"""예시판을 만들고, 저장한 선택을 현재 Orca 채팅 또는 실행 중인 AI에 전달한다."""
import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
from secrets import token_hex
import subprocess
import sys
from time import monotonic
from uuid import UUID
import webbrowser


CSS = '''*{box-sizing:border-box}body{margin:0;font:17px/1.55 var(--font-sans,"Malgun Gothic",sans-serif);background:var(--background,#fff);color:var(--foreground,#171717)}
article{border-top:1px solid var(--border,#ddd);padding:12px 0}p{margin:6px 0}[hidden]{display:none!important}
button{font:inherit;min-height:48px;border-radius:var(--radius,8px);border:1px solid var(--border,#bbb);background:var(--secondary,#f3f3f3);color:var(--secondary-foreground,#171717);padding:8px 18px;cursor:pointer}
button:focus-visible,textarea:focus-visible{outline:3px solid var(--ring,#2563eb);outline-offset:2px}
.pick{display:flex;gap:12px;width:100%;text-align:left;padding:12px}.pick small{display:block;font-size:16px}.pick span{min-width:0;overflow-wrap:anywhere}
.pick i{flex:0 0 30px;height:30px;border:2px solid currentColor;border-radius:6px;font:bold 22px/26px sans-serif;text-align:center}
.pick[aria-checked=true]{outline:3px solid var(--ring,#2563eb)}.pick[aria-checked=true] i:after{content:"✓"}
em{font-style:normal;font-size:14px;border-radius:99px;padding:2px 10px;background:var(--primary,#171717);color:var(--primary-foreground,#fff)}
.pic{width:60%;zoom:.6;margin:10px auto;padding:14px;background:var(--muted,#f3f3f3);border-radius:var(--radius,8px);overflow:auto}
.pic img{display:block;max-width:100%;margin:auto}
textarea{display:block;width:100%;min-height:56px;font:inherit;padding:10px;margin:6px 0 10px;background:var(--background,#fff);color:inherit;border:1px solid var(--input,#bbb);border-radius:var(--radius,8px)}
#thumbs{display:flex;flex-wrap:wrap;gap:10px}#thumbs figure{margin:0;width:200px;max-width:46%}
#thumbs .pic{width:100%;zoom:.5;max-height:220px;margin:0;overflow:hidden}
#save{background:var(--primary,#171717);color:var(--primary-foreground,#fff)}'''

JS = r'''const $=id=>document.getElementById(id)
const articles=[...document.querySelectorAll('article[data-n]')]
const picked=article=>article.querySelector('.pick').getAttribute('aria-checked')==='true'
const names=()=>articles.filter(picked).map(a=>a.dataset.n+'번 '+a.dataset.t).join(', ')

function draw(){
  $('mine').textContent=names()||'아직 없음'
  $('res').hidden=true
  $('thumbs').replaceChildren(...articles.filter(picked).map(a=>{
    const figure=document.createElement('figure')
    const picture=a.querySelector('.pic').cloneNode(true)
    const caption=document.createElement('figcaption')
    picture.classList.remove('on')
    caption.textContent=a.dataset.n+'번'
    figure.append(caption,picture)
    return figure
  }))
}
for(const article of articles){
  const button=article.querySelector('.pick')
  const picture=article.querySelector('.pic')
  button.onclick=()=>{button.setAttribute('aria-checked',!picked(article));draw()}
}
$('cancel').onclick=()=>{
  for(const article of articles)article.querySelector('.pick').setAttribute('aria-checked','false')
  $('memo').value=''
  draw()
}
function setBusy(active){
  for(const control of document.querySelectorAll('.pick,#memo,#save,#cancel'))control.disabled=active
}
async function copy(out){
  out.hidden=false
  out.focus()
  out.select()
  try{if(document.execCommand('copy'))return true}catch(error){}
  try{await navigator.clipboard.writeText(out.value);return true}catch(error){return false}
}
$('save').onclick=async()=>{
  const opinion=$('memo').value.trim().replace(/\s+/g,' ')
  const excluded=articles.filter(a=>!picked(a)).map(a=>a.dataset.n+'번').join(', ')
  const out=$('out')
  out.value=MARK+' '+document.title+': '+(names()||'고른 것 없음')+
    (excluded?'. 안 고른 것: '+excluded:'')+(opinion?'. 의견: '+opinion:'')
  $('res').hidden=false
  out.hidden=true
  $('msg').textContent='선택을 보내는 중이에요.'
  setBusy(true)
  if(DIRECT){
    try{
      const response=await fetch(location.href,{method:'POST',body:out.value})
      const reply=await response.json()
      if(response.ok){
        $('msg').textContent=reply.delivered?'이 대화에 보냈어요.':'예시판 도우미가 선택을 받았어요.'
        return
      }
    }catch(error){}
  }
  const copied=await copy(out)
  const desktopBridge=!DIRECT&&WATCHER&&!/Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)
  if(copied&&desktopBridge)out.hidden=true
  $('msg').textContent=copied
    ? (desktopBridge?'저장했어요. 이 대화로 보내고 있어요. 1분 뒤에도 안 보이면 채팅 칸에서 Ctrl+V를 눌러 주세요.':'복사했어요. 채팅 칸에 붙여넣어 보내 주세요.')
    : '아래 글을 골라 뒀어요. 복사해서 채팅 칸에 붙여넣어 보내 주세요.'
  setBusy(false)
}
'''


def 만들기(파일, 제목, 예시들, *, 도우미=False):
    """도우미를 실제로 시작할 때만 도우미=True를 지정한다."""
    표 = '[예시판 %s]' % token_hex(6)
    부분들 = [f'<!doctype html><html lang="ko"><head><meta charset="utf-8">'
             f'<meta name="viewport" content="width=device-width"><title>{escape(제목)}</title>'
             f'<style>{CSS}</style></head><body><p>여러 개를 함께 고를 수 있어요. 다시 누르면 취소돼요.</p>']
    for 번호, 예시 in enumerate(예시들, 1):
        이름 = escape(예시['이름'], quote=True)
        추천 = ' <em>추천</em>' if 예시.get('추천') else ''
        설명 = escape(예시.get('설명', ''))
        비교 = ''.join(f'<p><b>{제목}</b> {escape(예시[키])}</p>'
                      for 제목, 키 in (('좋은 점', '좋은점'), ('아쉬운 점', '아쉬운점')) if 예시.get(키))
        부분들.append(
            f'<article data-n="{번호}" data-t="{이름}">'
            f'<button class="pick" role="checkbox" aria-checked="false"><i></i>'
            f'<span><b>{번호}. {이름}</b>{추천}<small>{설명}</small></span></button>'
            f'{비교}<div class="pic" id="pic-{번호}">{예시["그림"]}</div></article>'
        )
    부분들.append(
        '<article><p><b>내가 고른 것</b> <span id="mine" aria-live="polite">아직 없음</span></p>'
        '<div id="thumbs"></div><label>전체 의견<textarea id="memo" maxlength="1000"></textarea></label>'
        '<button id="save">이대로 저장</button> <button id="cancel">취소</button>'
        '<div id="res" hidden><p id="msg" role="status"></p>'
        '<textarea id="out" readonly aria-label="복사할 글"></textarea></div></article>'
        f'<script>const MARK="{표}";const DIRECT=false;const WATCHER={str(도우미).lower()};{JS}</script></body></html>'
    )
    Path(파일).write_text(''.join(부분들), encoding='utf-8')


def 오르카명령():
    실행파일 = os.environ.get('ORCA_CLI_COMMAND')
    세션 = os.environ.get('ORCA_AGENT_SESSION_ID', '').removeprefix('orca_session_id:')
    if not 실행파일 or not Path(실행파일).is_file():
        return None
    try:
        주소 = 'orca_session_id:' + str(UUID(세션))
    except ValueError:
        return None
    # --now 가 없으면 AI가 일하는 동안에는 줄에서 기다리느라 저장한 선택이 안 온 것처럼 보인다.
    return [실행파일, 'agent', 'send', 주소, '--environment', 'local', '--json', '--now']


def 오르카전달(명령, 선택):
    # 셸을 거치지 않고 이 판을 만든 대화에만 보낸다.
    try:
        결과 = subprocess.run([*명령, '--text', 선택], capture_output=True, text=True,
                            encoding='utf-8', timeout=25, check=False)
        return 결과.returncode == 0 and json.loads(결과.stdout).get('ok') is True
    except (OSError, subprocess.TimeoutExpired, UnicodeError, ValueError, AttributeError):
        return False


def 클립보드():
    try:
        from tkinter import Tk, TclError
        창 = Tk()
    except (ImportError, RuntimeError):
        return None, None, None
    except TclError:
        return None, None, None
    창.withdraw()

    def 읽기():
        try:
            return 창.clipboard_get()
        except TclError:
            return ''

    def 되돌리기(보낸글, 원래글):
        # 그사이 주인이 다른 것을 복사했으면 건드리지 않는다.
        # shortcut: 글만 되돌린다. 그림이나 파일을 복사해 둔 상태였다면 비워진다.
        if 읽기() == 보낸글:
            창.clipboard_clear()
            if 원래글:
                창.clipboard_append(원래글)
            창.update()

    return 창, 읽기, 되돌리기


def 열기(파일, 초=7100, 띄우기=None, *, 전송=None, 클립보드사용=True):
    """브라우저나 노트북 클립보드에서 한 번 받아 전송한 뒤 결과를 남긴다."""
    자료 = Path(파일).read_text(encoding='utf-8')
    표 = re.search(r'const MARK="(\[예시판 [a-f0-9]+\])"', 자료)
    if not 표:
        raise ValueError('예시판 파일인지 확인해 주세요.')
    표 = 표[1] + ' '
    주소 = '/' + token_hex(16)
    받음 = []
    창, 읽기, 되돌리기 = 클립보드() if 클립보드사용 else (None, None, None)
    처음복사 = 읽기() if 읽기 else None
    원래글 = '' if (처음복사 or '').startswith(표) else 처음복사

    def 받기(선택):
        if 받음 or not 선택.startswith(표) or len(선택.encode('utf-8')) > 16000:
            return False
        받음.append(선택)
        전달 = 전송(선택) if 전송 else False
        받음.append(전달)
        return True

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def 답(self, 코드, 본문=b'', 종류='application/json'):
            self.send_response(코드)
            self.send_header('Content-Type', f'{종류}; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            try:
                self.wfile.write(본문)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

        def do_GET(self):
            if self.path != 주소:
                return self.답(404)
            반환할판 = 자료.replace('const DIRECT=false;', 'const DIRECT=true;', 1)
            self.답(200, 반환할판.encode('utf-8'), 'text/html')

        def do_POST(self):
            if self.path != 주소:
                return self.답(404)
            if self.headers.get('Origin') not in (None, f'http://127.0.0.1:{self.server.server_port}'):
                return self.답(403)
            try:
                크기 = int(self.headers['Content-Length'])
                if not 0 < 크기 <= 16000:
                    return self.답(413)
                선택 = self.rfile.read(크기).decode('utf-8')
            except (ValueError, TypeError):
                return self.답(400)
            if not 받기(선택):
                return self.답(400)
            성공 = 전송 is None or 받음[1]
            self.답(200 if 성공 else 502, json.dumps({'delivered': 받음[1]}).encode('utf-8'))

    try:
        with HTTPServer(('127.0.0.1', 0), Handler) as 서버:
            서버.timeout = .25
            if 띄우기:
                띄우기(f'http://127.0.0.1:{서버.server_port}{주소}')
            마감 = monotonic() + 초
            while not 받음 and monotonic() < 마감:
                서버.handle_request()
                선택 = 읽기() if 읽기 else ''
                if 선택 == 처음복사:
                    continue
                if not 선택.startswith(표):
                    원래글 = 선택
                elif 받기(선택) and 받음[1]:
                    되돌리기(선택, 원래글)
    finally:
        if 창:
            창.destroy()
    if not 받음:
        print('기다리는 시간이 끝났어요.', flush=True)
        return False
    print(받음[0], flush=True)
    if 전송 and not 받음[1]:
        print('이 대화에 자동 전달됐는지 확인할 수 없습니다.', file=sys.stderr, flush=True)
        return False
    return True


def 시작():
    parser = argparse.ArgumentParser()
    parser.add_argument('파일', type=Path)
    parser.add_argument('--브라우저', action='store_true', help='직접 전송할 수 있는 노트북 브라우저에서 연다.')
    parser.add_argument('--백그라운드', action='store_true', help='Orca 채팅이 끝나도 도우미를 계속 실행한다.')
    설정 = parser.parse_args()
    명령 = 오르카명령()
    if 설정.백그라운드:
        if not 명령:
            parser.error('Orca 채팅에서 실행하거나, --백그라운드 없이 AI가 이 작업의 출력을 받게 해 주세요.')
        파일 = 설정.파일.resolve(strict=True)
        실행 = [sys.executable, '-B', str(Path(__file__).resolve()), str(파일)]
        if 설정.브라우저:
            실행.append('--브라우저')
        분리 = {'creationflags': subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
              } if os.name == 'nt' else {'start_new_session': True}
        subprocess.Popen(실행, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, **분리)
        print('예시판 도우미를 시작했어요.', flush=True)
        return True
    return 열기(설정.파일, 띄우기=webbrowser.open if 설정.브라우저 else None,
              전송=(lambda 선택: 오르카전달(명령, 선택)) if 명령 else None)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(0 if 시작() else 1)