"""Extract authorized forwarded-record cards from an already verified outer UI index.
Keeps original inner timestamps, uses native Save As for media, and never plays audio.
"""
from pathlib import Path
import argparse,json,re,sys,time,subprocess,hashlib
from pywinauto import Desktop
from pywinauto.uia_defines import IUIA
from pywinauto.uia_element_info import UIAElementInfo
from pywinauto.controls.uiawrapper import UIAWrapper
from PIL import Image
import win32gui,win32con,win32api,pyautogui

D=Desktop(backend='uia')
def activate(w):
    h=w.handle;win32gui.ShowWindow(h,win32con.SW_RESTORE)
    win32gui.SetWindowPos(h,win32con.HWND_TOPMOST,0,0,0,0,win32con.SWP_NOMOVE|win32con.SWP_NOSIZE|win32con.SWP_SHOWWINDOW)
    try:win32gui.SetForegroundWindow(h)
    except Exception:
        win32api.keybd_event(win32con.VK_MENU,0,0,0)
        try:win32gui.SetForegroundWindow(h)
        finally:win32api.keybd_event(win32con.VK_MENU,0,win32con.KEYEVENTF_KEYUP,0)
    if win32gui.GetForegroundWindow()!=h:
        r=win32gui.GetWindowRect(h);point=(r[0]+min(180,(r[2]-r[0])//2),r[1]+15)
        if win32gui.GetAncestor(win32gui.WindowFromPoint(point),win32con.GA_ROOT)==h:pyautogui.click(*point);time.sleep(.1)
    if win32gui.GetForegroundWindow()!=h:raise RuntimeError('Target window lost focus; stopped before sending input')

def focused():return UIAWrapper(UIAElementInfo(IUIA().iuia.GetFocusedElement()))

def split_time(raw):
    mt=re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日 (\d{1,2}):(\d{2})$',raw)
    if not mt:return raw,''
    y,mo,d,h,mi=map(int,mt.groups());return raw[:mt.start()].strip(),f'{y:04}-{mo:02}-{d:02} {h:02}:{mi:02}'

def title_from(raw):
    mt=re.search(r'聊天记录(.*?的聊天记录)',raw)
    if not mt:raise ValueError('Not a forwarded-record card')
    return mt.group(1)

def identify_sender(header_path,title,ocr_script):
    candidates=title.removesuffix('的聊天记录').split('和')
    if len(candidates)==1:return candidates[0],{'method':'single participant in native title'}
    run=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ocr_script),'-ImagePath',str(header_path)],capture_output=True,encoding='utf-8-sig',timeout=15)
    if run.returncode:return '发送人未识别',{'error':run.stderr}
    result=json.loads(run.stdout);key=re.sub(r'[^\w\u4e00-\u9fff]','',result['text']).lower()
    matches=[c for c in candidates if re.sub(r'[^\w\u4e00-\u9fff]','',c).lower() in key]
    return (matches[0] if len(matches)==1 else '发送人未识别'),{'ocr':result,'candidates':candidates}

def apply_sender_templates(results,template_path):
    """Only use caller-supplied, visually verified native header templates."""
    supplied=json.loads(template_path.read_text(encoding='utf-8-sig'))
    def fingerprint(path):
        with Image.open(path) as im:
            return hashlib.sha256(im.convert('RGB').crop((0,0,135,25)).tobytes()).hexdigest()
    templates={}
    for name,value in supplied.items():
        p=Path(value);p=p if p.is_absolute() else template_path.parent/p
        templates[name]=(p,fingerprint(p))
    def walk(messages):
        for m in messages:
            if m.get('header_evidence'):
                matches=[name for name,(_,h) in templates.items() if fingerprint(m['header_evidence'])==h]
                if len(matches)==1:
                    name=matches[0]
                    if m['sender'] not in ['发送人未识别',name]:raise ValueError('Sender evidence conflicts: '+m['id'])
                    m['sender']=name;m['sender_evidence']['verified_header_match']={'method':'exact native header pixel match','template':str(templates[name][0]),'crop':[0,0,135,25]}
            walk(m.get('children',[]))
    for record in results.values():walk(record['children'])

def native_save(item,w,outdir,node):
    activate(w);rect=item.rectangle();item.click_input(button='right',coords=(140,min(75,rect.height()-10)));time.sleep(.1)
    menu=w.child_window(title='另存为...',control_type='MenuItem')
    if not menu.exists(timeout=.4):pyautogui.press('esc');raise RuntimeError('Native Save As is unavailable')
    menu.click_input();dialog=w.child_window(title='另存为...',control_type='Window');dialog.wait('exists',timeout=3)
    edit=dialog.child_window(auto_id='1001',control_type='Edit');name=Path(edit.get_value()).name or (node+'.png');name=re.sub(r'[<>:"/\\|?*]','_',name)
    if not Path(name).suffix:name+='.png'
    target=outdir/(node+'_'+name)
    if target.exists():dialog.child_window(auto_id='2',control_type='Button').click_input();return target
    edit.set_edit_text(str(target));dialog.child_window(auto_id='1',control_type='Button').click_input()
    deadline=time.monotonic()+8
    while not target.exists() and time.monotonic()<deadline:time.sleep(.15)
    if not target.exists():raise RuntimeError('Save As did not produce a file')
    return target

def advance_view(w,l):
    # Qt builds differ: in the tested build three wheel units move only 3 px.
    # Measure actual displacement before increasing the wheel delta, keeping overlap.
    def positions():
        return {(str(i.element_info.runtime_id),i.window_text()):i.rectangle().top for i in l.children()}
    activate(w);bounds=l.rectangle();before=positions()
    pyautogui.moveTo(bounds.right-15,bounds.top+60);pyautogui.scroll(-3);time.sleep(.15)
    after=positions();shifts=[before[k]-v for k,v in after.items() if k in before and before[k]>v]
    if shifts:
        moved=min(shifts);target=max(80,int(bounds.height()*.35))
        extra=min(300,max(0,int(3*(target-moved)/moved)))
        if extra:pyautogui.scroll(-extra);time.sleep(.2)

def extract_detail(w,outdir,node,ocr_script,depth=0):
    if depth>6:raise RuntimeError('Nested forward depth exceeds six')
    w=D.window(handle=w.handle);activate(w);title=w.window_text();l=w.child_window(class_name='mmui::RecyclerListView')
    l.set_focus();l.type_keys('{HOME}');time.sleep(.15)
    messages=[];seen=set();previous_view=None;stable=0
    for page in range(400):
        activate(w);bounds=l.rectangle();items=l.children();view=[]
        for item in items:
            info=item.element_info;rect=item.rectangle();view.append((info.name,rect.top,rect.bottom))
            key=(str(info.runtime_id),info.name)
            if key in seen or not info.name or info.class_name=='mmui::ChatItemView':continue
            # Wait until this message's sender header and the menu hit area are visible.
            if rect.top<bounds.top or rect.top+min(85,rect.height()-5)>bounds.bottom:continue
            seen.add(key)
            if True:
                ident=f'{node}-{len(messages):04d}';body,ts=split_time(info.name);rect=item.rectangle()
                # Qt forwards paint sender names without exposing them as child UI elements.
                # Capture only this item's visible sender header; Windows OCR reads that header.
                header=outdir/(ident+'_sender.png');preview=outdir/(ident+'_row.png')
                item.capture_as_image().save(str(preview));pyautogui.screenshot(region=(rect.left+65,rect.top+5,240,35)).save(str(header))
                sender,evidence=identify_sender(header,title,ocr_script)
                bubble=info.class_name=='mmui::ChatBubbleItemView'
                kind='image' if 'ImageItem' in info.class_name else 'video' if 'VideoItem' in info.class_name else 'voice' if 'VoiceItem' in info.class_name else 'file' if bubble and body.startswith('文件') else 'location' if bubble and body.startswith('位置') else 'voice_placeholder' if re.match(r'^\[语音\]',body) else 'forward' if bubble and body.startswith('聊天记录') else 'text'
                m={'id':ident,'sender':sender,'timestamp':ts,'text':body,'type':kind,'attachments':[],'raw_ui':info.name,'sender_evidence':evidence,'header_evidence':str(header),'preview_evidence':str(preview)}
                if kind in ['image','video','file']:
                    try:
                        p=native_save(item,w,outdir,ident);m['attachments'].append({'path':str(p),'name':p.name.split('_',1)[-1]})
                    except Exception as ex:m['unavailable']='媒体未能保存：'+str(ex)
                elif kind=='location':
                    m['map_card']={'path':str(preview),'viewport':[70,36,247,max(1,min(164,rect.height()-36))],'search_query':body.removeprefix('位置')}
                elif kind=='voice_placeholder':m['unavailable']='转发明细仅含语音占位文字，没有可播放或可转写的音频。'
                elif kind=='voice':m['unavailable']='此条为语音消息，尚未取得转写文字。'
                elif kind=='forward':
                    before={x.handle for x in D.windows() if x.class_name()=='mmui::RecordDetailWindow'}
                    item.click_input(coords=(150,70));time.sleep(.3);nw=[x for x in D.windows() if x.class_name()=='mmui::RecordDetailWindow' and x.handle not in before]
                    if len(nw)!=1:m['unavailable']='未能唯一定位嵌套转发明细窗口'
                    else:
                        try:m['children']=extract_detail(nw[0],outdir,ident,ocr_script,depth+1)
                        finally:nw[0].close();activate(w)
                messages.append(m);(outdir/(node+'_progress.json')).write_text(json.dumps(messages,ensure_ascii=False,indent=2),encoding='utf-8')
                print('INNER',ident,kind,sender,ts,flush=True)

        signature=tuple(view)
        if signature==previous_view:
            stable+=1
            if stable>=3:break
        else:stable=0
        previous_view=signature;advance_view(w,l)
    else:raise RuntimeError('Forward record scroll limit reached before end')
    return messages

def run(chat,outer_path,outdir,ocr_script,sender_templates=None):
    outer=json.loads(outer_path.read_text(encoding='utf-8'));outdir.mkdir(parents=True,exist_ok=True)
    targets=[(idx,r) for idx,r in enumerate(outer) if r['class']=='mmui::ChatBubbleItemView' and ' 聊天记录' in r['raw']]
    allowed_titles={title_from(r['raw']) for _,r in targets}
    if any(x.class_name()=='mmui::RecordDetailWindow' and x.window_text() in allowed_titles for x in D.windows()):
        raise RuntimeError('A matching detail window is already open; close the known task window before retrying')
    hs=[x for x in D.windows() if x.class_name()=='mmui::SearchMsgUniqueChatWindow' and x.window_text()==f'与"{chat}"的聊天记录']
    if not hs:raise RuntimeError('Open and verify the exact contact history window first; no input was sent')
    history=D.window(handle=hs[0].handle)
    l=history.child_window(title='聊天记录',control_type='List');result_path=outdir/'forwarded_records.json'
    results=json.loads(result_path.read_text(encoding='utf-8')) if result_path.exists() else {}
    for idx,row in targets:
        if str(idx) in results:
            record=results[str(idx)]
            if record.get('source_raw')!=row['raw']:raise ValueError('Resume source differs; use a new output folder')
            if record.get('status')=='expanded':continue
        print('OPEN_FORWARD',idx,flush=True)
        activate(history)
        cancel=history.child_window(title='取消多选',control_type='Button')
        if cancel.exists(timeout=.1):cancel.click_input()
        l.set_focus();l.type_keys('{HOME}');time.sleep(.15)
        first=l.children()[0];first.click_input(button='right',coords=(120,45));time.sleep(.12)
        history.child_window(title='多选',control_type='MenuItem').click_input();time.sleep(.1)
        activate(history);l.set_focus();l.type_keys('{HOME}');time.sleep(.1)
        activate(history);pyautogui.press('down',presses=idx,interval=.04,_pause=False);time.sleep(.1)
        current=focused();short=row['raw'].removeprefix(chat+' ').removeprefix('一叶 ')
        for seek in range(120):
            if split_time(current.window_text())[1]==split_time(short)[1] and title_from(row['raw']) in current.window_text():break
            activate(history);pyautogui.press('down',_pause=False);time.sleep(.055);current=focused()
        else:raise RuntimeError(f'Outer timestamp verification failed at {idx}: '+current.window_text())
        history.child_window(title='取消多选',control_type='Button').click_input();time.sleep(.1)
        hits=[x for x in l.children() if x.class_name()=='mmui::ChatBubbleItemView' and split_time(x.window_text())[1]==split_time(short)[1] and ('聊天记录'+title_from(row['raw'])) in x.window_text()]
        if len(hits)!=1:raise RuntimeError(f'Cannot uniquely locate outer forward {idx}')
        title=title_from(row['raw']);before={x.handle for x in D.windows() if x.class_name()=='mmui::RecordDetailWindow'}
        activate(history);hits[0].click_input(coords=(160,75));time.sleep(.3)
        windows=[x for x in D.windows() if x.class_name()=='mmui::RecordDetailWindow' and x.handle not in before]
        if len(windows)!=1 or windows[0].window_text()!=title:raise RuntimeError(f'Cannot verify opened detail window for {idx}')
        w=windows[0]
        try:children=extract_detail(w,outdir,'f'+str(idx),ocr_script)
        finally:w.close()
        results[str(idx)]={'forward_title':title,'children':children,'status':'expanded','source_raw':row['raw']}
        (outdir/'forwarded_records.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8');print('FORWARD_DONE',idx,len(children),flush=True)
    if sender_templates:
        apply_sender_templates(results,sender_templates)
        result_path.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    return results

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chat',required=True);p.add_argument('--outer-json',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--ocr-script',type=Path,default=Path(__file__).with_name('ocr_text.ps1'));p.add_argument('--sender-templates',type=Path);a=p.parse_args()
    previous={x.handle:bool(win32gui.GetWindowLong(x.handle,win32con.GWL_EXSTYLE)&win32con.WS_EX_TOPMOST) for x in D.windows() if x.class_name()=='mmui::SearchMsgUniqueChatWindow' and x.window_text()==f'与"{a.chat}"的聊天记录'}
    try:run(a.chat,a.outer_json.resolve(),a.out.resolve(),a.ocr_script.resolve(),a.sender_templates.resolve() if a.sender_templates else None)
    finally:
        for hwnd,topmost in previous.items():
            if win32gui.IsWindow(hwnd):win32gui.SetWindowPos(hwnd,win32con.HWND_TOPMOST if topmost else win32con.HWND_NOTOPMOST,0,0,0,0,win32con.SWP_NOMOVE|win32con.SWP_NOSIZE|win32con.SWP_NOACTIVATE)

