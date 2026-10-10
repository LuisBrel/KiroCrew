"""Reader-visible evidence boundaries for the existing single-file guide."""
from __future__ import annotations
import json
from pathlib import Path
from tools.claim_evidence import audit, load_snapshot, research_queue


def prepare(package, roots):
    root=Path(roots[0]) if roots else None
    report=audit(package,root=root)
    if not report['valid']: raise ValueError('Claim evidence invalid: '+'; '.join(report['errors'][:6]))
    return report


def add_status(doc, report):
    from tools.gen_utils import add_callout
    coverage=report['coverage']; counts=report.get('counts',{})
    if report['publication_ready']:
        message='Declared teaching-field reviews are complete and the cited evidence files match their records. This is reviewed support, not a guarantee of universal truth.'
    else:
        message=(f"{counts.get('declared_claims',0)} selected claim(s) have evidence records; "
          f"{coverage['fields_reviewed']} of {coverage['fields_total']} inventoried teaching fields have a complete recorded review. "
          'The rest remains unassessed at claim level. Source references, a polished diagram and a successful code run do not verify the entire course.')
    add_callout(doc,message,label='Evidence and uncertainty',kind='info',auto_math=False)


def add_appendix(doc, package, report):
    from tools.gen_utils import add_readable_paragraphs, add_callout
    def prose(value):
        from docx.shared import Pt
        start=len(doc.paragraphs)
        add_readable_paragraphs(doc,str(value),max_chars=500,auto_math=False)
        for paragraph in doc.paragraphs[start:]:
            paragraph.paragraph_format.space_after=Pt(2)
            paragraph.paragraph_format.line_spacing=1.10
    doc.add_heading('How this guide uses AI knowledge and evidence',level=2)
    prose('The model may propose explanations, analogies, connections and exercises. Its memory is not treated as a source. Outside factual additions require permission and source review; inference and fictional examples remain labelled separately.')
    prose('A support record identifies an exact claim and retained passage. The automated check verifies text, locators, hashes and review metadata. Whether the passage truly supports the claim is a recorded reviewer judgement, not a conclusion proved by the software. Agreement between repeated model answers is not independent evidence.')
    prose('Report an error using the lesson or claim ID and contrary evidence. Preserve the original source wording and distinguish any proposed correction. Current claims require rechecking when their review deadline expires.')
    prose('Claim-review status: '+report['status']+'. The opening evidence notice gives overall coverage; selected records do not certify the whole guide.')
    ledger=package.get('grounding',{})
    if not ledger.get('claims'):return
    doc.add_heading('Selected claim-support records',level=3)
    sources={s['id']:s for s in ledger['sources']}
    def target_label(pointer):
        parts=pointer.split('/')
        try:
            if len(parts)>4 and parts[1]=='units' and parts[3]=='sections':
                unit=package['units'][int(parts[2])];section=unit['sections'][int(parts[4])]
                return str(section['number'])+' '+section['title']
        except (KeyError,ValueError,IndexError):
            pass
        return pointer
    for claim in ledger['claims']:
        labels={'supported':'Source-support review recorded','inferred':'Reasoned inference — not an official source claim',
                'illustrative':'Authored example — not measured evidence','unverified':'Unverified — do not treat as established',
                'disputed':'Disputed — inspect both accounts'}
        displayed=claim['target']['text']
        # A known formula field is explicit mathematical content. Preserve native
        # Word equations here without enabling math guessing for review prose.
        if claim['target']['pointer'].endswith('/expression') and not displayed.strip().startswith('$'):
            displayed='$'+displayed+'$'
        add_callout(doc,displayed,label=claim['id']+' · '+labels[claim['status']],kind='info',auto_math=False)
        prose('Lesson: '+target_label(claim['target']['pointer'])+'. The technical ledger retains the exact field location.')
        for support in claim['support']:
            source=sources[support['source_id']]
            prose('Evidence: '+source['title']+'; '+source['edition']+'; retained excerpt lines '+
              str(support['start_line'])+'–'+str(support['end_line'])+'. Accessed '+source['accessed_on']+'.')
            if source.get('url'):prose(source['url'])
        if claim.get('reasoning'):prose('Inference: '+claim['reasoning'])
        if claim.get('limitations'):prose('Scope limit: '+claim['limitations'])
        prose('How to challenge or check it: '+claim['challenge'])
    for conflict in ledger.get('conflicts',[]):
        doc.add_heading('Source disagreement · '+conflict['id'],level=3)
        prose('Supplied account: '+conflict['source_statement'])
        prose('Alternative account: '+conflict['alternative_statement'])
        prose('Disposition: '+conflict['disposition']+'. '+conflict['rationale'])


def write_assets(package, report, source_root, assets):
    assets=Path(assets);assets.mkdir(parents=True,exist_ok=True)
    (assets/'claim_evidence_report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    (assets/'research_queue.json').write_text(json.dumps(research_queue(package,report),indent=2,ensure_ascii=False)+'\n')
    # Only registered, previously checked UTF-8 evidence excerpts are copied.
    for source in package.get('grounding',{}).get('sources',[]):
        payload=load_snapshot(source,Path(source_root))
        target=(assets/source['snapshot']['path']).resolve()
        target.relative_to(assets.resolve())
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(payload.encode('utf-8'))
