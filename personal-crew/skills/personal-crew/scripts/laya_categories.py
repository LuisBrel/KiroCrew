"""Shared, provisional topic labels for local Laya decisions."""
import hashlib
import os
from pathlib import Path

MODEL_REVISION = 'f9e501c2080cc57c13d6887820329758f5351125'
MODEL_SHA256 = '804ef8802b4cac7a67913b0cfb8448659e934a50284aaa867b98d7d9a6e7d1e0'
MODEL_FOLDER = 'laya-typed-decisions-' + MODEL_REVISION[:12]
MODEL_HASHES = {'model.safetensors': MODEL_SHA256,
                'encoder/config.json': '5268d24ad3b77c8151de5dcb0762ba4391619aad9ab0bda33e36fb083cfeae6d',
                'mlx_config.json': 'fe0d126c46e70e28e47767801b15e3219280484ce298cab6aadcd339ca242cae',
                'rl_agent_config.json': 'd99c800b818cb1a60734adba961c27abeaff2d142bb9fc473edb34b7de32fde9',
                'tokenizer/tokenizer.json': '6c8aaa9a542084f2457eab775d4eeb51f92a70c0fd9de28d5edb0ddec3c08d30',
                'tokenizer/tokenizer_config.json': '08d4cf3ac4dca381759441b85b91a6d40e688471dcd33d15d6649eb0a9a854d1'}

LABELS = {'AI research paper or scientific findings': 'research paper',
          'Open source code, repository, developer tools': 'code repository or tool',
          'New model announcement or model weights': 'AI model release',
          'AI engineering methods and technical deployment': 'AI engineering technique',
          'AI jobs, careers, certification and courses': 'career or learning',
          'Company or industry news, opinion or miscellaneous': 'other'}


def verify_model_directory(model_dir):
    model_dir = Path(model_dir)
    if any(not (model_dir / name).is_file() for name in MODEL_HASHES):
        raise FileNotFoundError('Pinned Laya checkpoint incomplete; run the explicit Laya bootstrap.')
    for name, expected in MODEL_HASHES.items():
        digest = hashlib.sha256()
        with (model_dir / name).open('rb') as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError('Pinned Laya checkpoint checksum mismatch: ' + name)


def load_local_classifier(app_root):
    """Load only the verified, app-owned checkpoint; never download at run time."""
    import laya_mlx
    override = os.environ.get('PERSONAL_CREW_LAYA_DIR')
    model_dir = Path(override).expanduser() if override else Path(app_root) / 'data' / 'models' / MODEL_FOLDER
    verify_model_directory(model_dir)
    return laya_mlx.load(str(model_dir), local_files_only=True)


def classify_text(agent, text):
    answer = agent.predict(text[:6000], {'category': {'type': 'choice',
                           'instructions': 'Choose the best principal subject, not incidental mentions. Distinguish model releases from company news and technical methods.',
                           'criteria': list(LABELS)}})
    choice = answer['answers']['category']['choice']
    if choice not in LABELS:
        raise ValueError('invalid category')
    return LABELS[choice]
