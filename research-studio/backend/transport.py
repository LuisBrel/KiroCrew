"""Bounded list views; exact records are available by explicit authenticated read."""
from copy import deepcopy
from .common import digest


def _string_list(value):
    """A record's stored list of strings, or None when that field is damaged.

    The record body is owner-editable, so the derived counts below must not trust
    its shape. A missing or wrong-typed field used to raise an unlabelled KeyError
    (or TypeError) out of the snapshot and records views; it now names the field
    instead, so one damaged record cannot blank the whole list.
    """
    return value if isinstance(value, list) and all(isinstance(item, str) for item in value) else None


def record_summary(record):
    row=deepcopy(record);omitted=[];damaged=[]
    if row['kind']=='document':
        pages=_string_list(row.get('pages'))
        if pages is None:row.pop('pages',None);damaged.append('pages')
        else:row['page_count']=len(pages);row['total_characters']=sum(map(len,pages));row.pop('pages');omitted.append('pages')
    elif row['kind']=='challenge_suite':
        cases=row.get('cases')
        if isinstance(cases,list):row['case_count']=len(cases);row.pop('cases');omitted.append('cases')
        else:row.pop('cases',None);damaged.append('cases')
    elif row['kind']=='evaluation':
        rows=row.get('rows')
        row['result_count']=len(rows) if isinstance(rows,list) else None
        if not isinstance(rows,list):damaged.append('rows')
        row.pop('rows',None);omitted.append('rows')
    elif row['kind'] in ('job','plan'):
        if 'evaluation_rows' in row:row['evaluation_row_count']=len(row.pop('evaluation_rows'));omitted.append('evaluation_rows')
        scope=row.get('scope')
        if isinstance(scope,dict):
            large=('input_records','episodes','attempt','claim','candidate','evaluation_suite','active_prompt')
            row['scope']={k:v for k,v in scope.items() if k not in large}
            if any(k in scope for k in large):omitted.append('scope contextual records')
        else:row.pop('scope',None);damaged.append('scope')
    elif row['kind']=='run':
        for key in ('code','dataset_csv','execution'):
            if key in row:row.pop(key);omitted.append(key)
        out=row.get('output',{})
        if isinstance(out,dict):
            for key in ('means_small','means_large','splits'):
                if key in out:
                    if isinstance(out[key],list):row['output'][key+'_count']=len(out[key])
                    else:damaged.append('output.'+key)
                    out.pop(key);omitted.append('output.'+key)
    elif row['kind']=='model_request' and len(row.get('prompt',''))>4000:
        row['prompt']=row['prompt'][:4000];omitted.append('prompt remainder')
    elif row['kind']=='imported_record':
        original=row.get('original')
        if isinstance(original,dict):
            row['original']={k:v for k,v in original.items() if k in ('id','kind','title','section','tool','created_at')};omitted.append('original content')
        else:row.pop('original',None);damaged.append('original')
    if omitted or damaged:
        row['_list_view']={'omitted_fields':omitted,'exact_record_hash':digest(record),'notice':'Summary only. Fetch the exact authenticated record before relying on omitted content.'}
        if damaged:
            row['_list_view']['damaged_fields']=sorted(set(damaged))
            row['_list_view']['damaged_notice']='A stored field is missing or the wrong type; this summary omits it. Fetch the exact record.'
    return row


def snapshot_summary(snapshot):
    return {**snapshot,'records':[record_summary(r) for r in snapshot['records']]}
