#!/usr/bin/env python3
"""社員特別販売「対象商品画像リスト」PDFから、行ごとの商品名・割引率・画像を抽出する。

使い方:
    python3 extract_rows.py <画像リスト.pdf> <出力ディレクトリ>

出力:
    rows.json       行データ（カテゴリ・商品名・割引率・画像xref一覧）
    images_b64.json 画像xref -> {ext, b64}

依存: PyMuPDF (pip install pymupdf)
PDFの前提: 左=リスト区分、中央=商品名、右寄り=商品画像、右端=割引率（例 30%）の表形式。
割引率の文字位置を行の基準にして、同じ高さの商品名と画像をその行に割り当てる。
"""
import pymupdf
import json
import re
import os
import sys
import base64


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    pdf_path, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    doc = pymupdf.open(pdf_path)
    rows = []
    img_bytes = {}

    for pno, page in enumerate(doc):
        words = page.get_text('words')
        anchors = []
        for w in words:
            if w[0] > 560 and re.fullmatch(r'\d+%', w[4]):
                anchors.append({'y': (w[1] + w[3]) / 2, 'discount': w[4],
                                'page': pno + 1, 'cat': '', 'names': [],
                                'images': []})
        if not anchors:
            print('page', pno + 1, 'no anchors')
            continue
        anchors.sort(key=lambda a: a['y'])

        def nearest(y):
            return min(anchors, key=lambda a: abs(a['y'] - y))

        for w in words:
            x0, y0, x1, y1, text = w[:5]
            yc = (y0 + y1) / 2
            if yc < 100 or x0 > 560:
                continue
            a = nearest(yc)
            if abs(a['y'] - yc) > 45:
                continue
            if x0 < 100:
                a['cat'] = (a['cat'] + text).strip()
            elif x0 < 390:
                a['names'].append((y0, text))

        for img in page.get_image_info(xrefs=True):
            x0, y0, x1, y1 = img['bbox']
            yc = (y0 + y1) / 2
            if yc < 100:
                continue
            a = nearest(yc)
            if abs(a['y'] - yc) > 45:
                continue
            xref = img['xref']
            a['images'].append({'xref': xref, 'x': x0, 'w': x1 - x0, 'h': y1 - y0})
            if xref not in img_bytes:
                d = doc.extract_image(xref)
                img_bytes[xref] = (d['ext'], d['image'])

        for a in anchors:
            a['names'] = [t for _, t in sorted(a['names'])]
            a['images'].sort(key=lambda i: i['x'])
            rows.append(a)

    print('rows', len(rows))
    print('rows without images', sum(1 for r in rows if not r['images']))
    print('unique images', len(img_bytes))

    with open(os.path.join(out_dir, 'rows.json'), 'w') as f:
        json.dump(rows, f, ensure_ascii=False)
    with open(os.path.join(out_dir, 'images_b64.json'), 'w') as f:
        json.dump({str(x): {'ext': e, 'b64': base64.b64encode(b).decode()}
                   for x, (e, b) in img_bytes.items()}, f)
    print('saved to', out_dir)


if __name__ == '__main__':
    main()
