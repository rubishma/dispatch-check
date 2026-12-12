"""运行 python src/review.py 批次目录。仅在本机获取密钥，默认只读。"""
from pathlib import Path
import json
import os
import sys
import batch
import feishu
from check import ROOT


def review(client, folder, log, approved=None):
    feishu.schema(client)
    tokens = []
    count = feishu.sync(client, batch_dir=folder, apply=approved is not None,
                        log=log, approved=approved, collect=tokens)
    return count, tokens[0]


def main(folder):
    import tkinter as tk
    from tkinter import messagebox
    folder = Path(folder).resolve()
    _, _, fixed, _ = batch.load(folder)
    settings = ROOT/'work'/'flow.local'
    config = json.loads(settings.read_text(encoding='utf8')) if settings.exists() else {}
    win = tk.Tk()
    win.title('发货核对 · 本批飞书预览')
    win.geometry('610x485')
    win.configure(padx=20, pady=16)
    tk.Label(win,text=folder.name + ('   补单批次' if fixed else '   首批样例'),
             font=('Microsoft YaHei',12,'bold')).pack()
    tk.Label(win,text='仅用于完整可见的专用模拟表。先预览，写入需另行确认。').pack(pady=6)
    fields = {}
    for key in ('FS_APP_ID','FS_BASE','FS_TABLE','FS_APP_SECRET'):
        row=tk.Frame(win)
        row.pack(fill='x', pady=2)
        tk.Label(row,text=key,width=17,anchor='w').pack(side='left')
        box = tk.Entry(row,show='*' if key.endswith('SECRET') else '')
        if not key.endswith('SECRET'):
            box.insert(0,config.get(key,os.getenv(key,'')))
        box.pack(side='left',expand=True,fill='x')
        fields[key]=box
    fields['FS_APP_SECRET'].focus_set()
    display=tk.Text(win,height=9,width=70)
    display.pack(pady=10)
    def log(msg):
        display.insert('end',msg+'\n')
        display.see('end')
        with (folder/'飞书预览.log').open('a',encoding='utf8') as f:
            print(msg,file=f)
        win.update_idletasks()

    def run():
        display.delete('1.0','end')
        btn.config(state='disabled')
        try:
            if not all(box.get().strip() for box in fields.values()):
                raise ValueError('请在本机填写完整参数')
            for key,box in fields.items():
                os.environ[key]=box.get().strip()
            fields['FS_APP_SECRET'].delete(0,'end')
            log('正在核对本批文件及飞书字段…')
            client=feishu.Client()
            count, token=review(client, folder, log)
            if not count:
                log('预览完成，无变更，未写入。')
            elif messagebox.askyesno('确认同步',f'将本批 {count} 项变更写入以上测试表？',default='no'):
                review(client, folder, log, token)
                log('写入并回读完成。')
            else:
                log('已取消，未写入。')
        except (ValueError, RuntimeError) as exc:
            log(str(exc))
        except Exception as exc:
            log('操作中止，检查配置及网络。'+type(exc).__name__)
        finally:
            os.environ.pop('FS_APP_SECRET',None)
            btn.config(state='normal')
    btn=tk.Button(win,text='预览本批变更',command=run)
    btn.pack()
    win.mainloop()


if __name__ == '__main__':
    main(sys.argv[1])
