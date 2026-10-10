"""Preserve bounded safe link rectangles from the compiler's unrotated PDF pages."""
from __future__ import annotations
import math
import hashlib
import json
import re
from urllib.parse import urlsplit
import pymupdf as fitz


def web_destination(value):
    if (not isinstance(value,str) or not value or len(value)>2048
        or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value) or '\\' in value):return None
    try:
        parsed=urlsplit(value)
        if parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username or parsed.password:return None
        parsed.port
    except ValueError:return None
    return value


def page_annotations(page,total_pages):
    if page.rotation:raise ValueError('Link overlay profile requires an unrotated compiler PDF')
    if type(total_pages) is not int or total_pages!=len(page.parent):raise ValueError('Page inventory mismatch')
    boundary=page.rect;result=[]
    if boundary.width<=0 or boundary.height<=0:raise ValueError('Invalid page extent')
    raw_links=page.get_links()
    if len(raw_links)>5000:raise ValueError('Unexpectedly large page link inventory')
    for link in raw_links:
        rect=fitz.Rect(link['from']) & boundary
        if rect.is_empty or not all(math.isfinite(x) for x in rect):continue
        row={'box':[round((rect.x0-boundary.x0)/boundary.width,6),round((rect.y0-boundary.y0)/boundary.height,6),
                    round(rect.width/boundary.width,6),round(rect.height/boundary.height,6)]}
        label=re.sub(r'\s+',' ',page.get_textbox(rect)).strip()[:180]
        if link.get('kind')==fitz.LINK_GOTO:
            target=link.get('page')
            if type(target) is not int or not 0<=target<total_pages:raise ValueError('Unresolved internal destination')
            target_page=page.parent[target]
            if target_page.rotation:raise ValueError('Rotated internal destination is unsupported')
            destination=target_page.rect
            point=link.get('to',fitz.Point(0,0))
            y=float(point.y) if hasattr(point,'y') else 0.0
            if not math.isfinite(y):raise ValueError('Nonfinite internal destination')
            row.update(page=target+1,y=round(max(0,min(1,(y-destination.y0)/destination.height)),6),
                       label=label or ('Go to page '+str(target+1)))
        elif link.get('kind')==fitz.LINK_URI:
            uri=web_destination(link.get('uri'))
            if uri is None:continue
            row.update(url=uri,label=label or 'Open referenced website')
        else:continue
        result.append(row)
        if len(result)>5000:raise ValueError('Unexpectedly large page link inventory')
    return result


def inventory_digest(pages):
    return hashlib.sha256(json.dumps(pages,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def validate_inventory(pages,page_count):
    if type(page_count) is not int or not 1<=page_count<=10000:
        raise ValueError('Invalid page count')
    if not isinstance(pages,list) or len(pages)!=page_count:raise ValueError('Link/page inventory mismatch')
    count=0
    for rows in pages:
        if not isinstance(rows,list) or len(rows)>5000:raise ValueError('Invalid page links')
        count+=len(rows)
        if count>100000:raise ValueError('Link inventory exceeds budget')
        for row in rows:
            if not isinstance(row,dict) or set(row) not in ({'box','page','y','label'},{'box','url','label'}):
                raise ValueError('Invalid link shape')
            box=row['box']
            if (not isinstance(box,list) or len(box)!=4
                or any(type(n) not in (int,float) or not math.isfinite(n) or n<0 or n>1 for n in box)
                or box[2]<=0 or box[3]<=0 or box[0]+box[2]>1.000002 or box[1]+box[3]>1.000002):
                raise ValueError('Invalid link rectangle')
            if not isinstance(row['label'],str) or not 1<=len(row['label'])<=180:raise ValueError('Invalid link label')
            if 'page' in row:
                if (type(row['page']) is not int or not 1<=row['page']<=page_count
                    or type(row['y']) not in (int,float) or not math.isfinite(row['y']) or not 0<=row['y']<=1):
                    raise ValueError('Invalid internal target')
            elif web_destination(row['url']) is None:raise ValueError('Unsafe external target')
    return {'pages':page_count,'total_links':count,
        'internal_links':sum('page' in row for rows in pages for row in rows),
        'external_links':sum('url' in row for rows in pages for row in rows)}
