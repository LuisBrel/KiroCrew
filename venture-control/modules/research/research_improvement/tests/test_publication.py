"""Native port doubles exercise readback/retry/denial; not live publication."""
import asyncio
import copy
import importlib.util
from pathlib import Path
import pytest

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('publication_tests',ROOT/'publication.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)


def result():
    return {'schema':'venture.model-study-result.v1','classification':'synthetic-no-private-data',
            'plan_sha256':'a'*64,'study':{'worker_sha256':'d'*64,'broker_sha256':'e'*64},'datasets':{'test':{'sha256':'f'*64}},'verdict':{'status':'eligible-for-independent-review','promotion_authorized':False},
            'heldout':[{'seed':7,'baseline':{'base_checkpoint_sha256':'b'*64,'data_split':'heldout','metrics':{'0':{'accuracy':1.,'n':256},'1':{'accuracy':.1,'n':256}}},
                        'candidate':{'base_checkpoint_sha256':'c'*64,'data_split':'heldout','metrics':{'0':{'accuracy':.99,'n':256},'1':{'accuracy':.5,'n':256}}}}]}


class Ports:
    def __init__(self):self.artifacts={};self.items={};self.denied=None;self.import_fails=False;self.saves=0;self.actions=[]
    async def authorize(self,action,digest):self.actions.append((action,digest));return action!=self.denied
    async def artifact_get(self,slug):return self.artifacts.get(slug)
    async def artifact_save(self,**payload):
        self.saves+=1;self.artifacts[payload['slug']]={**payload,'version':1};return self.artifacts[payload['slug']]
    async def knowledge_import(self,bundle):
        if self.import_fails:raise RuntimeError('simulated transport failure')
        for item in bundle['items']:self.items.setdefault(item['id'],item)
        return {'items':len(bundle['items']),'simulated':True}
    async def knowledge_item(self,identity):return self.items.get(identity)


def test_one_native_artifact_and_source_linked_graph_no_duplicate_on_retry():
    async def run():
        native=Ports();packet=P.preview(result())
        a=await P.publish(packet,native);b=await P.publish(packet,native)
        assert native.saves==1 and len(native.items)==1 and a==b
        assert a['artifact']['version']==1 and a['readback_matched'] is True
        assert a['production_promotion_authorized'] is False
        assert len(native.actions)==4
    asyncio.run(run())


@pytest.mark.parametrize('action',['publish-experiment-artifact','publish-experiment-knowledge'])
def test_separate_denials_never_use_global_fallback(action):
    async def run():
        native=Ports();native.denied=action
        with pytest.raises(PermissionError):await P.publish(P.preview(result()),native)
        assert len(native.items)==0
        assert native.saves==(0 if action.endswith('artifact') else 1)
    asyncio.run(run())


def test_partial_failure_preserves_artifact_and_retry_is_deduplicated():
    async def run():
        native=Ports();packet=P.preview(result());native.import_fails=True
        with pytest.raises(RuntimeError):await P.publish(packet,native)
        assert native.saves==1 and not native.items
        native.import_fails=False;await P.publish(packet,native)
        assert native.saves==1 and len(native.items)==1
    asyncio.run(run())


def test_content_collision_not_overwritten():
    async def run():
        packet=P.preview(result());n=Ports()
        n.artifacts[packet['artifact']['slug']]={**packet['artifact'],'version':1,'content':'foreign'}
        with pytest.raises(ValueError):await P.publish(packet,n)
        assert not n.items and n.saves==0
    asyncio.run(run())


def test_changed_proposal_is_not_published():
    async def run():
        packet=P.preview(result());packet['artifact']['content']='changed';n=Ports()
        with pytest.raises(ValueError):await P.publish(packet,n)
        assert not n.actions
    asyncio.run(run())


def test_private_data_format_is_refused_and_extra_fields_not_extracted():
    r=result();r['raw_corpus']='PRIVATE';r['credentials']='DO NOT EXPORT'
    preview=P.preview(r)
    assert 'PRIVATE' not in str(preview) and 'DO NOT EXPORT' not in str(preview)
    r['classification']='private-client'
    with pytest.raises(ValueError):P.preview(r)


def test_graph_edges_have_provenance_and_valid_endpoints():
    p=P.preview(result());a=p['artifact'];ref={'slug':a['slug'],'version':1,'content_sha256':p['content_sha256']}
    bundle=P.knowledge_bundle(p,ref);ids={e['id'] for e in bundle['entities']}
    for r in bundle['relations']:
        assert r['source_id'] in ids and r['target_id'] in ids
        assert r['source_item_id']==bundle['items'][0]['id']
    assert p['published'] is False


def test_knowledge_readback_required_for_success():
    async def run():
        class Bad(Ports):
            async def knowledge_item(self,identity):return None
        with pytest.raises(ValueError):await P.publish(P.preview(result()),Bad())
    asyncio.run(run())


@pytest.mark.parametrize('field,value',[('name','Unreviewed title'),('tags',['sensitive'])])
def test_metadata_cannot_change_outside_approved_content(field,value):
    packet=P.preview(result());packet['artifact'][field]=value
    with pytest.raises(ValueError):P.validate_preview(packet)


def test_evidence_connections_are_explicit():
    packet=P.preview(result());ref={'slug':packet['artifact']['slug'],'version':2,'content_sha256':packet['content_sha256']}
    bundle=P.knowledge_bundle(packet,ref)
    assert len(bundle['entities'])==6 and len(bundle['relations'])==5
    assert set(e['entity_type'] for e in bundle['entities'])=={'experiment','model','hypothesis','dataset','software'}
