import base64
import io
from types import SimpleNamespace

import pytest
from PIL import Image, PngImagePlugin

from backend import tutor_images


def png_payload(name='equation.png'):
    picture = Image.new('RGBA', (30, 12), (0, 0, 0, 0))
    picture.putpixel((3, 4), (10, 20, 30, 255))
    info = PngImagePlugin.PngInfo()
    info.add_text('secret-note', 'should be removed')
    data = io.BytesIO()
    picture.save(data, format='PNG', pnginfo=info)
    return {'name': name, 'mime': 'image/png', 'data': base64.b64encode(data.getvalue()).decode()}


def test_tutor_image_strips_metadata_and_keeps_visible_pixels():
    image = tutor_images.unpack(png_payload('../nested/<bad>.png'))
    assert image.name == '_bad_.png'
    with Image.open(io.BytesIO(image.data)) as normalized:
        assert not normalized.info
        assert normalized.getpixel((3, 4)) == (10, 20, 30)
        assert normalized.getpixel((0, 0)) == (255, 255, 255)


@pytest.mark.parametrize('patch', [{'mime': 'image/svg+xml'}, {'mime': 'image/jpeg'}, {'data': '&not base64;'}])
def test_tutor_image_rejects_invalid_attachments(patch):
    with pytest.raises(ValueError):
        tutor_images.unpack({**png_payload(), **patch})


def test_saved_bytes_are_scoped_to_the_course_session(tmp_path):
    root = tmp_path.resolve()
    image = tutor_images.unpack(png_payload())
    slot = 'learning-math-analysis-session-1'
    path = tutor_images.retain(root, slot, image)
    assert tutor_images.retain(root, slot, image) == path
    assert tutor_images.read_retained(root, slot, path.stem) == image.data
    assert tutor_images.reference(path) == f'![Tutor image](<{path}>)'
    with pytest.raises(ValueError):
        tutor_images.read_retained(root, 'learning-math-analysis-session-2', path.stem)
    with pytest.raises(ValueError):
        tutor_images.read_retained(root, '../..', path.stem)
    path.write_bytes(b'different')
    with pytest.raises(ValueError):
        tutor_images.read_retained(root, slot, path.stem)


def test_native_route_uses_host_vision_announcement_for_the_verified_model():
    runtime = SimpleNamespace(initialize_result={'seen': True}, supports_image_prompt=False)
    state = SimpleNamespace(sessions=SimpleNamespace(get_provider=lambda key: SimpleNamespace(_runtime=runtime)))
    slot = SimpleNamespace(key='session')
    verified = {'model': 'claude-opus-5.5', 'backend': 'kas'}
    assert tutor_images.native_input(state, slot, verified) is False
    runtime.supports_image_prompt = True
    assert tutor_images.native_input(state, slot, verified) is True
    assert tutor_images.native_input(state, slot, {**verified, 'model': 'text-only'}) is False
    runtime.initialize_result = {}
    assert tutor_images.native_input(state, slot, verified) is False
    assert tutor_images.native_input(SimpleNamespace(), slot, verified) is False


def test_transcribe_falls_back_to_qwen4_vlm_when_ocr_fails(monkeypatch):
    import asyncio
    image = tutor_images.unpack(png_payload())
    calls = []

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            pass

    async def fake_transcribe_with_model(_client, model, _prompt, _image, **_kw):
        calls.append(model)
        if model == tutor_images.OCR_MODEL:
            raise ValueError('OCR unavailable')
        return 'y = x^2 + 1'

    monkeypatch.setattr(tutor_images.local_tutor, 'completion_client', lambda _timeout: FakeSession())
    monkeypatch.setattr(tutor_images, '_transcribe_with_model', fake_transcribe_with_model)

    text = asyncio.run(tutor_images.transcribe(image))
    assert text == 'y = x^2 + 1'
    assert calls == [tutor_images.OCR_MODEL, tutor_images.QWEN4_VLM_MODEL]
