"""example-board 스킬을 이 컴퓨터의 AI들에 설치한다. 이미 있으면 건드리지 않는다."""
import os, shutil, sys
여기 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'example-board')
집 = os.path.expanduser('~')
sys.stdout.reconfigure(encoding='utf-8')
for 이름, 폴더 in (('클로드', '.claude'), ('코덱스', '.codex'), ('제미나이', '.gemini'), ('코파일럿', '.copilot')):
    if not os.path.isdir(os.path.join(집, 폴더)):
        print(f'{이름}: 없어서 건너뜀'); continue
    곳 = os.path.join(집, 폴더, 'skills', 'example-board')
    if os.path.exists(곳):
        print(f'{이름}: 이미 있어서 그대로 둠 - {곳}'); continue
    shutil.copytree(여기, 곳, ignore=shutil.ignore_patterns('__pycache__'))
    print(f'{이름}: 설치했어요 - {곳}')
