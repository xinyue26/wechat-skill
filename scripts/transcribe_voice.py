"""Transcribe one timestamp-identified voice message through WeChat's own UI."""
import argparse,json,re,sys,time
from pathlib import Path

def transcribe(chat,timestamp,max_messages=10000):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
    from pyweixin.WeChatTools import Navigator,Tools
    from pywinauto import Desktop
    from pywinauto.uia_defines import IUIA
    from pywinauto.uia_element_info import UIAElementInfo
    from pywinauto.controls.uiawrapper import UIAWrapper
    import pyautogui
    dt=time.strptime(timestamp,'%Y-%m-%d %H:%M')
    label=f'{dt.tm_year}年{dt.tm_mon}月{dt.tm_mday}日 {dt.tm_hour:02}:{dt.tm_min:02}'
    original=Tools.move_window_to_center
    def move(criteria,*a,**kw):
        if criteria.get('class_name')=='mmui::SearchMsgUniqueChatWindow':
            criteria=dict(criteria);criteria['title_re']=r'与[“\"]'+re.escape(chat)+r'[”\"]的聊天记录'
        return original(criteria,*a,**kw)
    Tools.move_window_to_center=staticmethod(move)
    try:w=Navigator.open_chat_history(friend=chat,search_pages=0,close_weixin=False)
    finally:Tools.move_window_to_center=original
    if w.child_window(title='取消多选',control_type='Button').exists(timeout=.1):w.child_window(title='取消多选',control_type='Button').click_input()
    history=w.child_window(title='聊天记录',control_type='List');history.set_focus();history.type_keys('{HOME}');time.sleep(.3)
    previous=None;repeats=0;found=False
    for _ in range(max_messages):
        info=UIAElementInfo(IUIA().iuia.GetFocusedElement());item=UIAWrapper(info)
        key=(str(info.runtime_id),info.name)
        if key==previous:
            repeats+=1
            if repeats>=4:break
        else:repeats=0
        if 'ChatVoice' in info.class_name and info.name.endswith(label):found=True;break
        previous=key;pyautogui.press('down',_pause=False);time.sleep(.08)
    if not found:raise RuntimeError('未在聊天记录列表中找到指定时间的语音；未进行转写。')
    # Locate this exact history message in the conversation before using its menu.
    item.click_input(button='right',coords=(100,35));time.sleep(.2)
    w.child_window(title='定位到聊天位置',control_type='MenuItem').click_input();time.sleep(.6)
    main=Desktop(backend='uia').window(class_name='mmui::MainWindow')
    voices=main.descendants(class_name='mmui::ChatVoiceItemView')
    if len(voices)!=1:raise RuntimeError('当前聊天区域出现多条语音，不能唯一确认目标；请先人工定位，未转换其他语音。')
    voice=voices[0];before=voice.window_text()
    def extract(text):
        m=re.match(r'^语音\d+"秒\s*(.*)$',text,re.S)
        return m.group(1).strip() if m else ''
    text=extract(before)
    if not text:
        voice.click_input(button='right',coords=(100,35));time.sleep(.2)
        menu=main.child_window(title='语音转文字',control_type='MenuItem')
        if not menu.exists(timeout=.8):pyautogui.press('esc');raise RuntimeError('该语音没有可用的“语音转文字”菜单。')
        menu.click_input();deadline=time.monotonic()+35
        while time.monotonic()<deadline:
            time.sleep(.5);text=extract(voice.window_text())
            if text and not any(x in text for x in ['转换中','正在转换','转文字失败','无法转换']):break
        else:raise RuntimeError('微信未返回转写文字；保留原语音标识，不推测内容。')
    return {'status':'ok','chat':chat,'timestamp':timestamp,'transcript':text,'method':'微信语音转文字','raw_ui':voice.window_text()}

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chat',required=True);p.add_argument('--timestamp',required=True);p.add_argument('--out',type=Path);p.add_argument('--max-messages',type=int,default=10000);a=p.parse_args()
    try:result=transcribe(a.chat,a.timestamp,a.max_messages)
    except Exception as e:print(json.dumps({'status':'error','error':str(e)},ensure_ascii=False));raise SystemExit(1)
    if a.out:a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
