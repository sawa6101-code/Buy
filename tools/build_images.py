#!/usr/bin/env python3
"""items.json の各商品に、画像リストPDFの行画像を照合して images.json を作る。

使い方:
python3 build_images.py <items.json> <作業ディレクトリ> <出力 images.json>

作業ディレクトリには extract_rows.py が出力した rows.json / images_b64.json が必要。
照合は商品名（シリーズ名）の正規化一致 → 部分一致 → 類似度（Dice係数）の順。
出力 images.json の形式: {"imgs": {xref: dataURI}, "map": {JANコード: xref}}
各行の代表画像として、面積が最大の画像を採用する。
"""
import json
import re
import sys
import unicodedata
import collections
import os


def norm_basic(s):
s = unicodedata.normalize('NFKC', str(s)).lower()
s = re.sub(r']*】', '', s)
s = re.sub(r'[\s　・\-ー/／]', '', s)
return s


def variants(name):
n = norm_basic(name)
vs = {n}
if n.endswith('シリーズ'):
vs.add(n[:-4])
else:
vs.add(n + 'シリーズ')
m = re.sub(r'[a-z]$', '', n)
if m!= n and len(m) >= 4:
vs.add(m)
return vs


def norm_fuzzy(s):
s = unicodedata.normalize('NFKC', str(s)).lower()
s = s.replace('(エス)', 'エスセレクト')
s = re.sub(r']*】', '', s)
s = re.sub(r'※.*$', '', s)
s = re.sub(r'各種|全品|シリーズ|サプリメント', '', s)
s = re.sub(r'\d+(\.\d+)?(ml|g|kg|粒|錠|本|枚|包|日分|個|回分|cm|mm|l)\b', '', s)
s = re.sub(r'[\s　・\-ー/／()（）]', '', s)
return s


def bigrams(s):
return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


def dice(a, b):
A, B = bigrams(a), bigrams(b)
return 2 * len(A & B) / (len(A) + len(B))


# ブランド名だけ一致して別商品の画像が付きそうなものは除外する
DENY = {'エイトザタラソオム', 'アンレーベル 入浴剤', 'カルテＨＤ 泡ボディウォッシュ',
'ナイス＆クイック ボディウォッシュ', 'ボタニスト ボディスクラブ２５０ｇ',
'いち髪 ＰＲＥＭＩＥＲ'}


def main():
if len(sys.argv)!= 4:
print(__doc__)
sys.exit(1)
items_path, work_dir, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
items = json.load(open(items_path))
rows = json.load(open(os.path.join(work_dir, 'rows.json')))
imgs_b64 = json.load(open(os.path.join(work_dir, 'images_b64.json')))

for r in rows:
names = [t for t in r['names'] if not t.startswith('【')]
r['clean_names'] = names
cands = set()
for t in names:
cands |= variants(t)
if len(names) > 1:
cands |= variants(''.join(names))
r['cands'] = cands
r['ncands'] = {norm_fuzzy(t) for t in names} | {norm_fuzzy(''.join(names))}
r['ncands'] = {c for c in r['ncands'] if len(c) >= 3}

index = collections.defaultdict(list)
for i, r in enumerate(rows):
for c in r['cands']:
index[c].append(i)

matched = {}
for ii, it in enumerate(items):
ivs = variants(it['name'])
parts = re.split(r'[/／]', it['name'])
if len(parts) > 1:
brand = re.split(r'[\s　]', it['name'])[0]
for p in parts:
ivs |= variants(p)
ivs |= variants(brand + p)
best = None
for v in ivs:
for ri in index.get(v, []):
r = rows[ri]
score = 100
if r['cat'] == it['cat']:
score += 10
if r['discount'] == it['discount']:
score += 5
if best is None or score > best[1]:
best = (ri, score)
if best:
matched[ii] = best[0]
continue
# 部分一致
iname = norm_basic(it['name'])
cands2 = []
for ri, r in enumerate(rows):
for c in r['cands']:
if len(c) >= 4 and (c in iname or iname in c):
score = 50 + min(len(c), len(iname))
if r['cat'] == it['cat']:
score += 10
if r['discount'] == it['discount']:
score += 5
cands2.append((score, ri))
if cands2:
cands2.sort(reverse=True)
matched[ii] = cands2[0][1]

exact_count = len(matched)

# 類似度による照合
fuzzy = 0
for ii, it in enumerate(items):
if ii in matched or it['name'] in DENY:
continue
iname = norm_fuzzy(it['name'])
best = (0, None)
for ri, r in enumerate(rows):
for c in r['ncands']:
s = dice(iname, c)
if c in iname or iname in c:
s = max(s, 0.85)
if r['discount'] == it['discount']:
s += 0.03
if r['cat'] in (it['cat'], it['dept']):
s += 0.03
if s > best[0]:
best = (s, ri)
if best[0] >= 0.50:
matched[ii] = best[1]
fuzzy += 1

print('exact/containment', exact_count, 'fuzzy', fuzzy,
'total', len(matched), '/', len(items))

out_imgs = {}
out_map = {}
for ii, ri in matched.items():
r = rows[ri]
if not r['images']:
continue
img = max(r['images'], key=lambda i: i['w'] * i['h'])
xref = str(img['xref'])
if xref not in out_imgs:
e = imgs_b64[xref]
mime = 'image/png' if e['ext'] == 'png' else 'image/jpeg'
out_imgs[xref] = f"data:{mime};base64,{e['b64']}"
out_map[items[ii]['jan']] = xref

print('unique images', len(out_imgs), 'items with image', len(out_map))
with open(out_path, 'w') as f:
json.dump({'imgs': out_imgs, 'map': out_map}, f)
print('wrote', out_path, os.path.getsize(out_path), 'bytes')


if __name__ == '__main__':
main()
