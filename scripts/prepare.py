"""Only patch a clean, pinned upstream checkout. Standard library only."""
import argparse, collections, hashlib, json, pathlib, re, subprocess, sys
HOME = pathlib.Path(__file__).resolve().parents[1]
I18N = 'src/shared/i18n/index.ts'
LOCALE = 'src/shared/i18n/locales/vi.json'
EN = 'src/shared/i18n/locales/en.json'
ANALYTICS = 'src/shared/lib/analytics.ts'
CONFIG = 'src-tauri/tauri.conf.json'
WIN = 'src-tauri/tauri.windows.conf.json'
ALLOW = {I18N, LOCALE, ANALYTICS, CONFIG, WIN}

def require(ok, msg):
    if not ok: raise ValueError(msg)

def read_json(path):
    def unique(pairs):
        d = {}
        for k,v in pairs:
            require(k not in d, f'Duplicate JSON key: {k}')
            d[k] = v
        return d
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)

def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def dictionary(path):
    d = read_json(path)
    require(isinstance(d,dict) and all(isinstance(k,str) and isinstance(v,str) for k,v in d.items()), f'Not a flat locale: {path}')
    return d

def markers(s):
    return collections.Counter(re.findall(r'\{[^{}]+\}|</?[a-zA-Z][^<>]*>',s))

def urls(s):
    return collections.Counter(x.rstrip('.,;:!?)]}') for x in re.findall(r'https?://[^\s<>"\']+',s))

def valid(en, vi):
    return bool(vi.strip()) and markers(en)==markers(vi) and not re.search(r'(?i)(?:javascript\s*:|<\s*(?:script|iframe|object|embed)\b|\bon\w+\s*=)',vi) and urls(en)==urls(vi)

def merge(current, base_en, base_vi, overrides):
    require(base_en.keys()==base_vi.keys(), 'Baseline keys differ')
    result, pending = {}, {}
    for k, en in current.items():
        old = base_en.get(k); vi = base_vi.get(k)
        override = overrides.get(k)
        if override is not None:
            require(isinstance(override,dict) and set(override)=={'en','vi'} and all(isinstance(v,str) for v in override.values()),f'Bad override {k}')
            if override['en']==en:
                require(valid(en, override['vi']),f'Invalid override {k}')
                result[k]=override['vi']; continue
        if old == en and vi is not None and valid(en,vi):
            result[k]=vi
        else:
            pending[k]={'en':en,'vi':'','previous_en':old,'previous_vi':vi,'reason':'new' if old is None else ('changed' if old!=en else 'validation')}
            # Omit the key: upstream's native English fallback handles plural rules too.
    return result,pending

def replace_once(s, old, new):
    require(s.count(old)==1, f'Upstream changed, review patch: {old[:100]}')
    return s.replace(old,new,1)

def patch_index(s):
    for old,new in [
        ('export type Lang = "en" | "zh" | "ru";', 'export type Lang = "en" | "zh" | "ru" | "vi";'),
        ('  ru: () => import("./locales/ru.json"),','  ru: () => import("./locales/ru.json"),\n  vi: () => import("./locales/vi.json"),'),
        ('  { value: "ru", label: "Русский" },','  { value: "ru", label: "Русский" },\n  { value: "vi", label: "Tiếng Việt" },'),
        ('    return "en";\n  } catch {\n    return "en";', '    return "vi";\n  } catch {\n    return "vi";'),
        ('{ en: "en", zh: "zh-CN", ru: "ru" }','{ en: "en", zh: "zh-CN", ru: "ru", vi: "vi" }'),
        ('{ en: "en-US", zh: "zh-CN", ru: "ru-RU" }','{ en: "en-US", zh: "zh-CN", ru: "ru-RU", vi: "vi-VN" }')]:
        s=replace_once(s,old,new)
    return s

def patch_analytics(s):
    # Check interface before replacing only this known telemetry module.
    exports=set(re.findall(r'(?m)^export (?:async )?function (\w+)\(',s))
    require(exports=={'analyticsEnabled','setAnalyticsEnabled','initAnalytics','trackSection','send'},'Analytics interface changed')
    require('https://www.google-analytics.com/g/collect' in s,'Analytics endpoint changed')
    return '''// Local privacy patch: launcher analytics deliberately disabled.\nexport function analyticsEnabled(): boolean { return false; }\nexport function setAnalyticsEnabled(_on: boolean): void {\n  try { localStorage.setItem("shardx.analytics", "off"); localStorage.removeItem("shardx-analytics-client-id"); localStorage.removeItem("shardx-analytics-session-count"); } catch { /* unavailable */ }\n}\nexport function initAnalytics(): Promise<void> { setAnalyticsEnabled(false); return Promise.resolve(); }\nexport async function trackSection(_section: string): Promise<void> {}\nexport async function send(_name: string, _params: Record<string, string | number> = {}, _section = ""): Promise<void> {}\n'''

def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True,encoding='utf-8').strip()

def changed(root):
    return set(git(root,'diff','--name-only','HEAD').splitlines()) | set(git(root,'ls-files','--others','--exclude-standard').splitlines())

def main():
    p=argparse.ArgumentParser(); p.add_argument('--source',type=pathlib.Path,required=True); p.add_argument('--tag',required=True); p.add_argument('--commit',required=True); p.add_argument('--out',type=pathlib.Path,required=True); a=p.parse_args()
    root=a.source.resolve(); out=a.out.resolve()
    require(not out.is_relative_to(root),'Report must be outside source')
    require(re.fullmatch(r'v\d+\.\d+\.\d+',a.tag),'Invalid release tag')
    require(re.fullmatch(r'[0-9a-f]{40}',a.commit) and git(root,'rev-parse','HEAD')==a.commit,'Commit mismatch')
    require(not changed(root),'Upstream checkout is not clean')
    require(read_json(root/'package.json')['version']==a.tag[1:],'Version mismatch')
    require(not (root/LOCALE).exists(),'Upstream already has Vietnamese; review required')
    base_en=dictionary(HOME/'translations/en.json'); base_vi=dictionary(HOME/'translations/vi.json')
    current=dictionary(root/EN); overrides=read_json(HOME/'translations/overrides.json'); require(isinstance(overrides,dict),'Overrides must be object')
    vi,pending=merge(current,base_en,base_vi,overrides)
    require(len(vi)>0 and len(vi)/len(current)>=0.75,'Translation coverage <75%; review required')
    index=patch_index((root/I18N).read_text(encoding='utf-8'))
    analytics=patch_analytics((root/ANALYTICS).read_text(encoding='utf-8'))
    config=read_json(root/CONFIG); win=read_json(root/WIN)
    require(config['version']==a.tag[1:],'Tauri version mismatch')
    # Disable signing artifacts and the upstream launcher update feed; leave engine updates alone.
    config['bundle']['createUpdaterArtifacts']=False
    updater=config.get('plugins',{}).get('updater')
    if updater is not None:
        require(isinstance(updater,dict) and updater.get('endpoints')==['https://github.com/ProxyShard/ShardBrowser/releases/latest/download/latest.json'],'Unexpected updater feed')
        updater['endpoints']=[]
    win.setdefault('bundle',{})['targets']=['nsis']
    # Keep original window config. Installer UI remains English (not the app).
    (root/I18N).write_text(index,encoding='utf-8'); (root/ANALYTICS).write_text(analytics,encoding='utf-8')
    dump(root/LOCALE,vi); dump(root/CONFIG,config); dump(root/WIN,win)
    paths=changed(root); require(paths==ALLOW,f'Unexpected modified files: {sorted(paths)}')
    out.mkdir(parents=True,exist_ok=True)
    dump(out/'translations-pending.json',pending)
    dump(out/'translation-overrides-template.json',{k:{'en':v['en'],'vi':''} for k,v in pending.items()})
    dump(out/'build-info.json',{'upstream':'https://github.com/ProxyShard/ShardBrowser','tag':a.tag,'commit':a.commit,'translated':len(vi),'total':len(current),'english_fallback':len(pending),'changed_paths':sorted(paths),'original_vi_sha256':hashlib.sha256((HOME/'translations/vi.json').read_bytes()).hexdigest(),'patched_sha256':{k:hashlib.sha256((root/k).read_bytes()).hexdigest() for k in sorted(paths)}})
    (out/'changes.diff').write_text(git(root,'diff','HEAD','--')+'\n',encoding='utf-8')
    print(f'{len(vi)}/{len(current)} translated; {len(pending)} English fallbacks; patch allowlist OK')
if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as e: sys.exit(f'BLOCKED: {e}')
