"""Read one authorized local date from an already verified exact-contact history window."""
from pathlib import Path
import argparse,json,re,time,sys
from datetime import date
from pywinauto import Desktop
import win32gui,win32con,pyautogui
from extract_forwarded_records import activate,focused

def scan(chat,target,out,max_messages=2000):
    desktop=Desktop(backend='uia')
    windows=[x for x in desktop.windows() if x.class_name()=='mmui::SearchMsgUniqueChatWindow' and x.window_text()==f'与"{chat}"的聊天记录']
    if not windows:raise RuntimeError('Open and verify the exact contact history window first')
    w=desktop.window(handle=windows[0].handle);h=w.handle
    was_topmost=bool(win32gui.GetWindowLong(h,win32con.GWL_EXSTYLE)&win32con.WS_EX_TOPMOST)
    out.parent.mkdir(parents=True,exist_ok=True);previews=out.parent/(out.stem+'_previews');previews.mkdir(exist_ok=True)
    rows=[];last=None;repeat=0;end_reason='';pending=[];last_day=None;undated_system=0
    try:
        activate(w);l=w.child_window(title='聊天记录',control_type='List')
        cancel=w.child_window(title='取消多选',control_type='Button')
        if cancel.exists(timeout=.1):cancel.click_input()
        l.set_focus();l.type_keys('{HOME}');time.sleep(.2)
        if not l.children():raise RuntimeError('History list is empty')
        l.children()[0].click_input(button='right',coords=(120,45));time.sleep(.15)
        w.child_window(title='多选',control_type='MenuItem').click_input();activate(w);l.set_focus();l.type_keys('{HOME}');time.sleep(.15)
        for _ in range(max_messages):
            activate(w);item=focused();info=item.element_info;raw=info.name
            if info.control_type not in ['CheckBox','ListItem']:raise RuntimeError('History message focus lost')
            key=(str(info.runtime_id),raw)
            if key==last:
                repeat+=1
                if repeat>=4:time.sleep(.5)
                if repeat>=8:end_reason='end_of_available_history';break
            else:
                repeat=0;mt=re.search(r'(\d{4})年(\d+)月(\d+)日 (\d+):(\d+)$',raw)
                if mt:
                    day=date(*map(int,mt.groups()[:3]))
                    if pending:
                        if last_day==target and day==target:rows.extend(pending);undated_system+=len(pending)
                        pending=[]
                    last_day=day
                    if day<target:end_reason='older_date_boundary';break
                    if day==target and info.class_name!='mmui::ChatItemView':
                        row={'raw':raw,'class':info.class_name,'runtime':str(info.runtime_id)}
                        if any(k in info.class_name for k in ['Image','Bubble','Voice','Video']):
                            preview=previews/f'{len(rows):04d}.png';item.capture_as_image().save(str(preview));row['preview']=str(preview.resolve())
                        rows.append(row);out.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
                elif raw and info.class_name=='mmui::ChatSystemInfoItemView':
                    pending.append({'raw':raw,'class':info.class_name,'runtime':str(info.runtime_id)})
                elif raw and info.class_name!='mmui::ChatItemView':raise RuntimeError('Message timestamp is unavailable; stopped instead of guessing its date: '+info.class_name)
            last=key;activate(w);pyautogui.press('down',_pause=False);time.sleep(.08)
        else:raise RuntimeError('Message limit reached before date boundary; output is incomplete')
        out.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    finally:
        if win32gui.IsWindow(h):
            cancel=w.child_window(title='取消多选',control_type='Button')
            if cancel.exists(timeout=.1):activate(w);cancel.click_input()
            win32gui.SetWindowPos(h,win32con.HWND_TOPMOST if was_topmost else win32con.HWND_NOTOPMOST,0,0,0,0,win32con.SWP_NOMOVE|win32con.SWP_NOSIZE|win32con.SWP_NOACTIVATE)
    return {'messages':len(rows),'date':target.isoformat(),'chat':chat,'out':str(out),'snapshot_local':time.strftime('%Y-%m-%d %H:%M:%S'),'end_reason':end_reason,'undated_system_between_target_dates':undated_system}

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chat',required=True);p.add_argument('--date',type=date.fromisoformat,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--max-messages',type=int,default=2000);a=p.parse_args()
    print(json.dumps(scan(a.chat,a.date,a.out.resolve(),a.max_messages),ensure_ascii=False))
