import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from register_learning_contract import split_contract, register_contract
from learning_hub import LearningHub

def restore(parts):
    root = None
    for part in parts:
        for item in json.loads(part)["fragments"]:
            tokens = [t.replace("~1", "/").replace("~0", "~") for t in item["pointer"].split("/")[1:]]
            value = item.get("value", {} if item.get("container") == "object" else [])
            if "string_offset" in item: value = item["text"]
            if not tokens:
                if "string_offset" in item and item["string_offset"]: root += value
                else: root = value
                continue
            parent = root
            for token in tokens[:-1]: parent = parent[int(token)] if isinstance(parent,list) else parent[token]
            key = int(tokens[-1]) if isinstance(parent,list) else tokens[-1]
            if isinstance(parent,list) and key == len(parent): parent.append(value)
            elif "string_offset" in item and item["string_offset"]: parent[key] += value
            else: parent[key] = value
    return root

class ContractTests(unittest.TestCase):
    def test_utf8_lossless_and_deterministic(self):
        value = {"units": [{"a/b~c": "Grün 🦉"*1000, "empty": [], "truth": True}, {"n": None}], "title": "German"}
        parts = split_contract(value, "a"*64, 2048)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= 2048 for p in parts))
        self.assertEqual(restore(parts), value)
        self.assertEqual(parts, split_contract(value, "a"*64, 2048))

    def test_atomic_registration_preserves_other_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); hub=LearningHub(root/"state");hub.initialize("german","test")
            source=root/"guide.json"; source.write_text(json.dumps({"lesson": "ü"*1100000},ensure_ascii=False))
            hub._change("german",lambda d: (d["curriculum"]["sources"].update({"unrelated":{"scope":"supplemental"}}) or {}))
            before,_=hub._store("german").read_snapshot()
            result=register_contract(hub,"german",source,root)
            after,data=hub._store("german").read_snapshot()
            self.assertGreater(result["parts"],1)
            for key in before["objects"]:
                if key != "curriculum": self.assertEqual(before["objects"][key],after["objects"][key])
            self.assertEqual(after["revision"],before["revision"]+1)
            for sid in result["source_ids"]: self.assertTrue(hub.read_source("german",sid)["text"])
            source.write_text('{"new_edition":true}')
            updated=register_contract(hub,"german",source,root)
            _,data=hub._store("german").read_snapshot()
            self.assertEqual(set(data["curriculum"]["sources"]),set(updated["source_ids"]) | {"unrelated"})
            self.assertTrue(set(result["source_ids"]).isdisjoint(data["curriculum"]["sources"]))

    def test_reserved_id_collision_preserves_unrelated_source(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); hub=LearningHub(root/"state");hub.initialize("german","test")
            source=root/"guide.json";source.write_text('{"x":1}')
            sid="contract-"+hashlib.sha256(source.read_bytes()).hexdigest()[:16]+"-1"
            unrelated={"path":"/unrelated.json","scope":"supplemental"}
            hub._change("german",lambda d: (d["curriculum"]["sources"].update({sid:unrelated}) or {}))
            before,_=hub._store("german").read_snapshot()
            with self.assertRaisesRegex(ValueError,"collision"):
                register_contract(hub,"german",source,root)
            after,data=hub._store("german").read_snapshot()
            self.assertEqual(before,after)
            self.assertEqual(data["curriculum"]["sources"][sid],unrelated)

    def test_capacity_failure_changes_no_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve(); hub=LearningHub(root/"state");hub.initialize("german","test")
            hub._change("german", lambda d: (d["curriculum"]["sources"].update({str(i):{} for i in range(100)}) or {}))
            before,_=hub._store("german").read_snapshot()
            source=root/"guide.json";source.write_text('{"x":1}')
            with self.assertRaisesRegex(ValueError,"Source limit"):register_contract(hub,"german",source,root)
            after,_=hub._store("german").read_snapshot();self.assertEqual(before,after)
            with self.assertRaisesRegex(ValueError,"100 source parts"):split_contract("x"*50000,"a"*64,512)
if __name__ == "__main__": unittest.main()
