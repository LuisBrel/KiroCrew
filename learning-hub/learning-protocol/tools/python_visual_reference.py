"""Foundation glossary and calculated visual examples for the Python program."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]

def expand(package):
    from tools.enrich_unified_courses import visual
    terms={x['term']:x['definition'] for x in package.get('glossary',[])}
    terms.update(json.loads((ROOT/'knowledge/python-zero-to-ai/learning-glossary.json').read_text()))
    package['glossary']=[{'term':term,'definition':definition} for term,definition in sorted(terms.items(),key=lambda x:x[0].casefold())]
    sections={str(s['number']):s for u in package['units'] for s in u['sections']}
    refs=[{'file':'Unified_Program_Notes.md','location':'Original calculated visual examples; retained Python/NumPy and mathematical definitions','role':'supplement'}]
    specs=[]
    specs.append(('11.1',visual({'kind':'matrix','panels':[{'label':'Column: shape (2, 1)','values':[[1],[2]]},{'label':'Row: shape (3,)','values':[[10,20,30]]},{'label':'Sum: shape (2, 3)','values':[[11,21,31],[12,22,32]]}],'caption':'Calculated broadcasting example. Each column value combines with every row value; neither array is flattened.'},'PY-BROADCAST-MATRIX','See the broadcasting result',refs,question='Which dimensions are broadcast, and what is the final shape?',answer='Trailing dimensions align as (2,1) and (1,3). The singleton dimensions expand to give shape (2,3).')))
    xs=[i/10 for i in range(-10,61)]
    specs.append(('16.1',visual({'kind':'plot','x_label':'Weight (dimensionless)','y_label':'Squared error (arbitrary units)','series':[{'label':'Loss = (weight - 3) squared','x':xs,'y':[(x-3)**2 for x in xs]}],'alt_text':'The parabola has its minimum loss of zero at weight 3. At weight zero the loss is 9 and the local gradient points toward decreasing weight, so gradient descent subtracts that negative gradient to move right.','caption':'Analytically calculated toy loss, not a measured neural-network training curve.'},'PY-LOSS-GEOMETRY','A gradient describes the local slope of a loss',refs,question='Where is the minimum, and why does descent from weight zero move toward larger weights?',answer='The minimum is at weight 3. The derivative at zero is 2(0-3) = -6; subtracting a positive learning rate times -6 increases the weight.')))
    specs.append(('24.1',visual({'kind':'plot','x_label':'First vector coordinate','y_label':'Second vector coordinate','series':[{'label':'Candidate (2,0)','x':[0,2],'y':[0,0]},{'label':'Query (1,0)','x':[0,1],'y':[0,0]},{'label':'Candidate (0,1)','x':[0,0],'y':[0,1]}],'alt_text':'The query and first candidate lie in the same horizontal direction with different lengths. The second candidate is perpendicular to them.','caption':'Line segments from the origin represent exact toy vectors. They are not measured semantic quality scores.'},'PY-VECTOR-GEOMETRY','Direction and magnitude are different',refs,question='Which candidate has cosine similarity 1 to the query, and which has cosine similarity 0?',answer='(2,0) has cosine similarity 1 because its direction matches. (0,1) has cosine similarity 0 because it is perpendicular.')))
    for number,spec in specs:
        current={v['id']:v for v in sections[number].get('visuals',[])}
        current[spec['id']]=spec
        sections[number]['visuals']=list(current.values())
    return package
