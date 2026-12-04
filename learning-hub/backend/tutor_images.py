"""Bound and route learner-supplied Tutor images without widening course tools."""
from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile

import aiohttp

from . import local_tutor

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
MAX_IMAGE_EDGE = 4096
MAX_SESSION_BYTES = 40 * 1024 * 1024
MAX_TRANSCRIPTION = 6000
DEFAULT_IMAGE_QUESTION = 'What can you read in this image?'
FORMATS = {'image/png': 'PNG', 'image/jpeg': 'JPEG', 'image/webp': 'WEBP'}
LOCAL_VISION = 'http://127.0.0.1:8095/v1/chat/completions'
OCR_MODEL = 'glm-ocr-mlx-8bit'
_NATIVE_MODELS = frozenset({'claude-opus-5.5'})
_SAFE_SESSION = re.compile(r'learning-[a-z0-9-]+-session-[a-zA-Z0-9_-]+\Z')


@dataclass(frozen=True)
class TutorImage:
    name: str
    mime: str
    data: bytes

    @property
    def data_url(self):
        return f'data:{self.mime};base64,' + base64.b64encode(self.data).decode('ascii')


def unpack(value):
    """Decode one raster and strip metadata before dispatch or storage."""
    from PIL import Image, ImageOps, UnidentifiedImageError

    if not isinstance(value, dict) or value.keys() != {'name', 'mime', 'data'}:
        raise ValueError('Choose one PNG, JPEG or WebP image.')
    name, mime, encoded = (value[key] for key in ('name', 'mime', 'data'))
    if not isinstance(name, str) or not isinstance(mime, str) or mime not in FORMATS:
        raise ValueError('Choose one PNG, JPEG or WebP image.')
    if not isinstance(encoded, str) or not 0 < len(encoded) <= (MAX_IMAGE_BYTES + 2) // 3 * 4:
        raise ValueError('Choose an image no larger than 4 MB.')
    name = re.sub(r'[^A-Za-z0-9._ -]+', '_', name.replace('\\', '/').rsplit('/', 1)[-1])[:100].strip(' .') or 'Image'
    try:
        raw = base64.b64decode(encoded, validate=True)
        if not 0 < len(raw) <= MAX_IMAGE_BYTES:
            raise ValueError('Choose an image no larger than 4 MB.')
        with Image.open(io.BytesIO(raw), formats=[FORMATS[mime]]) as picture:
            if picture.width * picture.height > MAX_IMAGE_PIXELS or max(picture.size) > MAX_IMAGE_EDGE:
                raise ValueError('Choose an image at most 4096 pixels on each side.')
            if getattr(picture, 'n_frames', 1) != 1:
                raise ValueError('Choose a still image.')
            # The canonical PNG retains text detail and carries no original EXIF, comments or location.
            rgba = ImageOps.exif_transpose(picture).convert('RGBA')
            normalized = Image.new('RGB', rgba.size, 'white')
            normalized.paste(rgba, mask=rgba.getchannel('A'))
            normalized.info.clear()
            output = io.BytesIO()
            normalized.save(output, format='PNG')
    except (binascii.Error, OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValueError('The image could not be read as its declared raster format.') from exc
    data = output.getvalue()
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError('Choose a smaller image. Its clean version exceeds 4 MB.')
    return TutorImage(name, 'image/png', data)


def native_input(state, slot, verified):
    """Use Core's native block route for the verified hosted model and handshake."""
    if verified.get('model') not in _NATIVE_MODELS:
        return False
    manager = getattr(state, 'sessions', None)
    lookup = getattr(manager, 'get_provider', None)
    provider = lookup(slot.key) if callable(lookup) else None
    runtime = getattr(provider, '_runtime', None)
    return bool(getattr(runtime, 'initialize_result', None)) and runtime.supports_image_prompt is True


def retain(root, slot_key, image):
    if not _SAFE_SESSION.fullmatch(slot_key):
        raise ValueError('The Tutor image session is invalid.')
    directory = root / 'tutor-images' / slot_key
    if directory.resolve() != directory:
        raise ValueError('The Tutor image directory is unavailable.')
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.resolve() != directory:
        raise ValueError('The Tutor image directory changed.')
    target = directory / (hashlib.sha256(image.data).hexdigest() + '.png')
    if target.is_symlink():
        raise ValueError('The Tutor image file changed.')
    if target.is_file():
        if target.stat().st_size != len(image.data) or target.read_bytes() != image.data:
            raise ValueError('The saved Tutor image differs from this attachment.')
        return target
    retained_bytes = sum(file.stat().st_size for file in directory.glob('*.png') if file.is_file())
    if retained_bytes + len(image.data) > MAX_SESSION_BYTES:
        raise ValueError('This chat has reached its image limit. Open a new Tutor chat to attach another image.')
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(image.data)
            stream.flush()
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
    return target


def reference(path):
    if any(character in str(path) for character in '\n\r<>'):
        raise ValueError('The Tutor image directory cannot be included in a chat turn.')
    return f'![Tutor image](<{path}>)'


def read_retained(root, slot_key, digest):
    if not _SAFE_SESSION.fullmatch(slot_key) or not re.fullmatch(r'[a-f0-9]{64}', digest):
        raise ValueError('Invalid Tutor image reference.')
    path = root / 'tutor-images' / slot_key / (digest + '.png')
    if path.resolve() != path or not path.is_file():
        raise ValueError('Tutor image is unavailable.')
    with path.open('rb') as file:
        data = file.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Tutor image is unavailable.')
    return data


QWEN4_VLM_MODEL = 'qwen4-35b-a3b-oq8e-mtp'


async def _transcribe_with_model(client, model, prompt, image, *, max_tokens=1000):
    request = {'model': model, 'max_tokens': max_tokens, 'temperature': 0,
               'messages': [{'role': 'user', 'content': [
                   {'type': 'image_url', 'image_url': {'url': image.data_url}},
                   {'type': 'text', 'text': prompt},
               ]}]}
    if model == QWEN4_VLM_MODEL:
        request['enable_thinking'] = False
    async with client.post(LOCAL_VISION, json=request, allow_redirects=False) as response:
        if response.status != 200:
            raise ValueError('Local image transcription is unavailable. Try an image-capable Tutor or type the text.')
        raw = bytearray()
        async for chunk in response.content.iter_chunked(16_384):
            raw.extend(chunk)
            if len(raw) > 100_000:
                raise ValueError('The local reading was too large. Crop the image to the relevant text.')
    result = json.loads(raw)
    choice = result['choices'][0]
    text = choice['message']['content']
    if result.get('model') != model or choice.get('finish_reason') != 'stop' or not isinstance(text, str):
        raise ValueError('Local image transcription did not finish. Crop the text and try again.')
    text = text.replace('\x00', '').strip()
    if not text or len(text) > MAX_TRANSCRIPTION:
        raise ValueError('The local reader could not produce usable text. Crop the image or enter the text yourself.')
    return text


async def transcribe(image):
    timeout = aiohttp.ClientTimeout(total=28, connect=2, sock_read=24)
    try:
        async with local_tutor.completion_client(timeout) as client:
            try:
                return await _transcribe_with_model(client, OCR_MODEL, 'Text Recognition:', image)
            except (ValueError, aiohttp.ClientError, TimeoutError, KeyError, IndexError, TypeError):
                return await _transcribe_with_model(
                    client,
                    QWEN4_VLM_MODEL,
                    'Transcribe all visible text, formulas (in LaTeX), tables, and key diagram labels from this image faithfully. Do not solve the problem.',
                    image,
                    max_tokens=1500,
                )
    except (aiohttp.ClientError, TimeoutError, KeyError, IndexError, TypeError) as exc:
        raise ValueError('Local image transcription is unavailable. Try an image-capable Tutor or type the text.') from exc
