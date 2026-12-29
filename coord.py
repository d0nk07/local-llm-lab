"""读取原生引擎退出时的计数器。仅保留数值，不复制原日志路径和正文。"""
import re
from pathlib import Path

EXPECTED={'zenpool':(8,128),'grid4':(4,128),'step64':(8,64)}
FIELDS={'verify_q8':('scheduled','fallback','device_ok','device_execs','grid','spacing'),
        'short_rows':('gu','down','fallback_gu','fallback_down'),
        'early_dispatch':('pre_bell_hits','pre_bell_fb','not_whole_or_direct','rows_out_of_range'),
        'cold_wave':('completed',)}

def counters(log):
    out={}
    for line in log.splitlines():
        for kind,fields in FIELDS.items():
            if 'moe-turbo: '+kind+' ' not in line:continue
            if kind in out:
                out[kind]={}
                continue
            vals=re.findall(r'\b([a-z_]+)[=:](\d+)\b',line)
            out[kind]={k:int(v) for k,v in vals if k in fields}
    return out

def collect(path):
    try:
        with Path(path).open('rb') as f:
            f.seek(max(0,f.seek(0,2)-262144))
            return counters(f.read().decode('utf8','replace'))
    except OSError:return {}

def evidence(name,data):
    row=data.get('verify_q8',{})
    if (row.get('grid'),row.get('spacing'))!=EXPECTED[name]:
        return False,'原生网格或间距记录缺失或不匹配'
    if row.get('device_ok')!=1 or row.get('device_execs',0)<=0 or row.get('scheduled',0)<=0:
        return False,'没有可核实的设备执行记录'
    return True,f"Q8 预取 · 网格 {row['grid']} · 步长 {row['spacing']} B · 设备执行 {row['device_execs']} 次（含预热）"

def gate(rows,logs):
    # 要求同一输入的全部生成令牌严格一致；拒绝只比较表面正确的不同输出
    ref={r['trial']:r.get('output_sha256') for r in rows if r['profile']=='zenpool'}
    messages={}
    for name in dict.fromkeys(r['profile'] for r in rows):
        ok,msg=evidence(name,logs.get(name,{}))
        group=[r for r in rows if r['profile']==name]
        if not all(ref.get(r['trial']) and r.get('output_sha256')==ref[r['trial']] for r in group):
            ok=False
            msg+=' · 生成令牌与基线不一致或缺少指纹'
        for r in group:r['evidence_ok']=ok
        messages[name]=msg
    return messages