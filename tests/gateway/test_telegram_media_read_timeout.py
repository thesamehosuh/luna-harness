"""Every Telegram media upload passes the long media read timeout.

Telegram processes an uploaded photo/video/document server-side before it
answers, so the wait for the response is unrelated to how fast the bytes went
out and can outlast the short read timeout the rest of the Bot API is tuned
for. ``_MEDIA_SEND_READ_TIMEOUT`` is the longer budget; a media send that
misses it fails on a slow upload and falls back to posting the bare URL as
text, so the picture never arrives as a picture.

``send_image`` was the gap: both of its ``send_photo`` calls -- the URL send
and the byte-upload fallback that handles up to 10MB -- went out on the short
timeout. Both are driven for real below and asserted on the ``read_timeout``
that actually reaches the Bot API.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from gateway.config import PlatformConfig  # noqa: E402
from plugins.platforms.telegram import adapter as tg  # noqa: E402
from plugins.platforms.telegram.adapter import TelegramAdapter  # noqa: E402


@pytest.fixture
def adapter():
    a = TelegramAdapter(PlatformConfig(enabled=True, token="fake-token"))
    a._bot = MagicMock()
    a._metadata_thread_id = lambda metadata: None
    a._thread_kwargs_for_send = lambda *args, **kwargs: {}
    a._notification_kwargs = lambda metadata: {}
    a._reply_to_message_id_for_send = lambda *args, **kwargs: None

    async def _direct(fn, payload, *args, **kwargs):
        return await fn(**payload)

    a._send_with_dm_topic_reply_anchor_retry = _direct
    return a


def _stub_download(monkeypatch, size: int):
    """Make the fallback's SSRF-safe client return ``size`` bytes."""

    class _Resp:
        content = b"x" * size

        def raise_for_status(self):
            return None

    class _Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def get(self, url):
            return _Resp()

    import tools.url_safety as url_safety

    monkeypatch.setattr(url_safety, "create_ssrf_safe_async_client", lambda **kw: _Client())


@pytest.mark.asyncio
async def test_large_document_has_time_to_upload_and_receive_response(adapter, tmp_path):
    archive = tmp_path / "fixture.7z"
    with archive.open("wb") as stream:
        stream.truncate(45_085_084)

    async def slow_upload(**kwargs):
        # Reproduce a slow transfer without sleeping or contacting Telegram.
        assert kwargs.get("write_timeout", 60) >= 180
        assert kwargs["read_timeout"] >= 180
        return MagicMock(message_id=23)

    adapter._bot.send_document = AsyncMock(side_effect=slow_upload)
    result = await adapter.send_document("123", str(archive), caption="fixture")
    assert result.success
    assert result.message_id == "23"
    adapter._bot.send_document.assert_awaited_once()


@pytest.mark.asyncio
async def test_standalone_large_document_uses_same_transfer_budget(tmp_path):
    from tools.send_message_senders import _telegram_send_one_media
    archive = tmp_path / "fixture.7z"
    with archive.open("wb") as stream:
        stream.truncate(45_085_084)

    async def slow_upload(**kwargs):
        assert kwargs.get("write_timeout", 20) >= 180
        assert kwargs.get("read_timeout", 5) >= 180
        return MagicMock(message_id=24)

    bot = MagicMock()
    bot.send_document = AsyncMock(side_effect=slow_upload)
    result = await _telegram_send_one_media(
        bot, 123, str(archive), False, caption=None, parse_mode=None,
        has_html=False, thread_kwargs={}, force_document=False,
    )
    assert result.message_id == 24
    bot.send_document.assert_awaited_once()


def test_upload_budget_is_bounded():
    from plugins.platforms.telegram.media_timeouts import upload_timeouts
    for size in (0, -1, 1024, 45_085_084, 2 * 1024**3):
        budget = upload_timeouts(size)
        assert 60 <= budget["read_timeout"] <= 600
        assert 60 <= budget["write_timeout"] <= 600


@pytest.mark.asyncio
async def test_standalone_topic_retry_rewinds_file_and_keeps_budget(tmp_path):
    from tools.send_message_senders import _telegram_send_one_media
    archive = tmp_path / "fixture.7z"
    with archive.open("wb") as stream:
        stream.truncate(45_085_084)
    calls = []

    async def upload(**kwargs):
        calls.append(kwargs)
        assert kwargs["document"].tell() == 0
        assert kwargs["write_timeout"] >= 180
        assert kwargs["read_timeout"] >= 180
        kwargs["document"].read(10)
        if len(calls) == 1:
            raise RuntimeError("Thread not found")
        assert "message_thread_id" not in kwargs
        return MagicMock(message_id=25)

    bot = MagicMock()
    bot.send_document = AsyncMock(side_effect=upload)
    result = await _telegram_send_one_media(
        bot, 123, str(archive), False, caption=None, parse_mode=None,
        has_html=False, thread_kwargs={"message_thread_id": 7}, force_document=False,
    )
    assert result.message_id == 25
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_standalone_upload_timeout_is_not_retried(tmp_path):
    from telegram.error import TimedOut
    from tools.send_message_senders import _telegram_send_one_media
    archive = tmp_path / "fixture.7z"
    archive.write_bytes(b"fixture")
    bot = MagicMock()
    bot.send_document = AsyncMock(side_effect=TimedOut())
    with pytest.raises(TimedOut):
        await _telegram_send_one_media(
            bot, 123, str(archive), False, caption=None, parse_mode=None,
            has_html=False, thread_kwargs={}, force_document=False,
        )
    bot.send_document.assert_awaited_once()


@pytest.mark.asyncio
async def test_send_image_url_path_uses_media_read_timeout(adapter, monkeypatch):
    monkeypatch.setattr("tools.url_safety.is_safe_url", lambda url: True)
    calls = []

    async def _photo(**kwargs):
        calls.append(kwargs)
        msg = MagicMock()
        msg.message_id = 1
        return msg

    adapter._bot.send_photo = AsyncMock(side_effect=_photo)

    result = await adapter.send_image("123", "https://example.com/pic.png", caption="hi")

    assert result.success
    assert calls[0]["read_timeout"] == tg._MEDIA_SEND_READ_TIMEOUT


@pytest.mark.asyncio
async def test_send_image_upload_fallback_uses_media_read_timeout(adapter, monkeypatch):
    """The >5MB fallback is the slowest send in the file — it needs it most."""
    monkeypatch.setattr("tools.url_safety.is_safe_url", lambda url: True)
    _stub_download(monkeypatch, 8 * 1024 * 1024)
    calls = []

    async def _photo(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise RuntimeError("Photo too big for a URL send")
        msg = MagicMock()
        msg.message_id = 2
        return msg

    adapter._bot.send_photo = AsyncMock(side_effect=_photo)

    result = await adapter.send_image("123", "https://example.com/big.png", caption="hi")

    assert result.success
    assert len(calls) == 2, "expected the byte-upload fallback to run"
    upload = calls[1]
    assert isinstance(upload["photo"], (bytes, bytearray))
    assert upload["read_timeout"] == tg._MEDIA_SEND_READ_TIMEOUT
