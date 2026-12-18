"""Generate Lovable task pages from visible V3 docs. Run with --check to detect drift."""
from pathlib import Path
import json, re, sys
root = Path(__file__).resolve().parents[1]
config = root / 'docs.json'
site = json.loads(config.read_text())
nav = site['navigation']['pages']
sections = {g['group']: g for g in nav if isinstance(g, dict)}
def pages(g):
    if isinstance(g, str):
        yield g
    elif not g.get('hidden'):
        for sub in g['pages']:
            yield from pages(sub)
def field(src, key):
    front = (root / (src + '.mdx')).read_text().split('---', 2)[1]
    m = re.search('^' + key + r':\s*(.+)$', front, re.M)
    return m.group(1).strip().strip('"') if m else ''
tasks = {}
for line in (root/'scripts/lovable-tasks.txt').read_text().splitlines():
    if not line: continue
    key, group, task, check = line.split('|')
    assert key not in tasks, key
    tasks[key] = (group, task, check)
aliases = {'gps-location':'gps-location-1', 'healthkit':'health-kit', 'oauth/apple':'o-auth-2-0/apple-auth',
           'admob/rewarded-ads':'rewarded-ads', 'onesignal/introduction':'onesignal'}
sources = list(pages(sections['Native Features']))
for name in ['Connectivity','Machine Learning','Wallets','Analytics','Payments','Authentication','Local Ecosystem']:
    for src in pages(sections[name]):
        if src in tasks:
            sources.append(src)
keys = [s.removeprefix('native-features/') for s in sources]
assert set(keys) == set(tasks), set(keys) ^ set(tasks)
outputs = {}
groups = {}
index = ['''---
title: "Lovable feature library"
description: "Find a Despia feature, paste the task into Lovable and check the result on a phone."
icon: "book"
---

First, [connect Despia MCP](/lovable/connect-mcp). Choose the change you want to make. Each task links to the current SDK instructions and includes a check for the installed app. [Start with the setup guide](/lovable/how-it-works) if this is your first build.
''']
for key in tasks:
    src = sources[keys.index(key)]
    group, task, check = tasks[key]
    dest = 'lovable/native-features/' + aliases.get(key,key)
    title = {'local-server/introduction':'Local Server','local-cdn/introduction':'Local CDN',
             'authentication/clerk/introduction':'Clerk', 'payments/revenuecat/introduction':'RevenueCat',
             'payments/stripe/introduction':'Stripe', 'analytics/appsflyer/introduction':'AppsFlyer',
             'analytics/posthog/introduction':'PostHog', 'onesignal/introduction':'OneSignal push notifications','onesignal/reference':'OneSignal API reference',
             'oauth/introduction':'Legacy sign-in','speech-recognition':'Speech recognition',
             'healthkit':'HealthKit (legacy)'}.get(key,field(src,'title'))
    assert title and dest not in outputs, dest
    description = field(src,'description') or task
    media = re.search(r'^<iframe [^\n]+youtube\.com/embed/[^\n]*?/>', (root/(src+'.mdx')).read_text(), re.M)
    video = '\n\n'+media.group() if media else ''
    notice = ''
    if group == 'Legacy integrations':
        notice = 'For existing integrations only. For new work, see ' + ('[Apple Health](/health-data/apple-health).' if key=='healthkit' else '[Easy OAuth](/native-features/oauth/easy-login-flow).')
    outputs[dest] = f'''---
title: {json.dumps(title,ensure_ascii=False)}
description: {json.dumps("Lovable guide. " + description, ensure_ascii=False)}
---

{notice + chr(10)*2 if notice else ""}{description}

[Open the current {title} implementation guide](/{src})

## Paste into Lovable

> {task} Use the Despia MCP and follow https://setup.despia.com/{src} for the exact integration. Work in the existing web project. Keep the browser usable and flag any provider or native build settings I need to change.

## Check the result

{check}{video}

[All Lovable tasks](/lovable/features) · [When to rebuild](/best-practices/updates/overview)
'''
    groups.setdefault(group,[]).append((dest,title,task))
for group,items in groups.items():
    index.append('## '+group+'\n')
    index.extend(f'- [{title}](/{dest}) — {task}' for dest,title,task in items)
    index.append('')
index.append('## More integrations and deployment guides\n')
for name in ['Local Ecosystem','Authentication','Payments','Analytics','Connectivity','Machine Learning','Wallets','Best Practices','Deployment','Editor','Roadblocks','Store Rejections']:
    refs = []
    for src in pages(sections[name]):
        title = field(src,'title')
        prefix = {'apple-ios':'Apple iOS','google-android':'Google Android','revenuecat':'RevenueCat','appsflyer':'AppsFlyer','posthog':'PostHog','local-cdn':'Local CDN'}.get(src.split('/')[-2],src.split('/')[-2].replace('-',' ').title()) + ' ' if '/' in src else ''
        refs.append(f'[{prefix if title.lower() in ("introduction","reference","overview","automatic","manual") else ""}{title}](/{src})')
    index.append('### '+name+'\n\n'+' · '.join(refs)+'\n')
outputs['lovable/features'] = '\n'.join(index).rstrip()+'\n'
guide = sections['Lovable']
guide.pop('hidden',None)
guide['expanded'] = False
guide['pages'] = ['lovable/connect-mcp','lovable/how-it-works','lovable/ownership','lovable/features'] + [
    {'group':name,'pages':[p for p,_,_ in entries]} for name,entries in groups.items()]
for old,src,title in [('native-features/gps-location','lovable/native-features/gps-location-1','GPS location'),
                      ('legacy-features/one-signal-v1','lovable/native-features/onesignal','OneSignal')]:
    outputs['lovable/'+old] = f'''---
title: "{title} for older Lovable projects"
---

[Use the current {title} guide](/{src}). Check the installed app version before replacing older calls. Keep the existing behavior for users who haven’t updated.
'''
    guide['pages'].append({'group':title+' archive','hidden':True,'pages':['lovable/'+old]})
changes = {root/(k+'.mdx'):v for k,v in outputs.items()}
raw = config.read_text()
begin = raw.index('      {\n        "group": "Lovable",')
end = raw.index('\n      }', begin) + len('\n      }')
formatted = '\n'.join('      '+line for line in json.dumps(guide,indent=2,ensure_ascii=False).splitlines())
changes[config] = raw[:begin]+formatted+raw[end:]
if json.loads(changes[config]) != site:
    sys.exit('Navigation changed outside Lovable')
for dest,body in changes.items():
    if dest.exists() and dest.read_text()==body: continue
    if '--check' in sys.argv: sys.exit('Run python3 scripts/lovable.py to refresh '+str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(body)
print(len(sources),'native references,',len(outputs),'generated pages')
