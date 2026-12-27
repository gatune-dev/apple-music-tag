from pathlib import Path
import json
from email.message import Message
from urllib.error import HTTPError

import pytest

from apit.store import motion_artwork


def test_create_animated_cover_prefers_validated_webp_and_preserves_originals(
    monkeypatch, tmp_path
):
    source = tmp_path / "01 - Track.m4a"
    source.write_bytes(b"audio")
    monkeypatch.setattr(
        motion_artwork,
        "_motion_hls_url",
        lambda *args: "https://cdn.apple.com/motion.m3u8",
    )
    monkeypatch.setattr(
        motion_artwork, "_select_highest_quality_hls_variant", lambda url: url
    )
    monkeypatch.setattr(motion_artwork, "_validate_source_video", lambda *args: None)
    commands = []

    def fake_run(command):
        commands.append(command)
        Path(command[-1]).write_bytes(b"generated animated image" * 100)

    monkeypatch.setattr(motion_artwork, "_run_ffmpeg", fake_run)

    result = motion_artwork.create_animated_cover(
        123, "us", tmp_path, ffmpeg="ffmpeg", ffprobe="ffprobe"
    )

    assert result == tmp_path / "cover-animated.webp"
    assert result is not None
    assert result.is_file()
    assert source.read_bytes() == b"audio"
    assert len(commands) == 2
    assert (
        commands[0][commands[0].index("-i") + 1] == "https://cdn.apple.com/motion.m3u8"
    )
    assert commands[0][commands[0].index("-c:v") + 1] == "copy"
    assert commands[1][commands[1].index("-c:v") + 1] == "libwebp_anim"
    assert commands[1][commands[1].index("-quality") + 1] == "90"
    assert commands[1][commands[1].index("-compression_level") + 1] == "4"
    assert "-lossless" not in commands[1]
    assert commands[1][commands[1].index("-fps_mode") + 1] == "passthrough"
    assert commands[1][commands[1].index("-t") + 1] == "30"
    assert commands[1][commands[1].index("-vf") + 1] == (
        "scale='min(1024,iw)':-2:flags=lanczos"
    )
    assert commands[1][commands[1].index("-fs") + 1] == str(18 * 1024 * 1024)
    master = tmp_path / "cover-animated-original.mp4"
    assert master.is_file()
    assert master.read_bytes() == b"generated animated image" * 100


def test_webp_conversion_failure_keeps_original_master_without_gif_fallback(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        motion_artwork,
        "_motion_hls_url",
        lambda *args: "https://cdn.apple.com/motion.m3u8",
    )
    monkeypatch.setattr(
        motion_artwork, "_select_highest_quality_hls_variant", lambda url: url
    )
    monkeypatch.setattr(motion_artwork, "_validate_source_video", lambda *args: None)

    def fake_run(command):
        if command[-1].endswith(".mp4"):
            Path(command[-1]).write_bytes(b"original video master" * 100)
            return
        raise RuntimeError("WebP encoder unavailable")

    monkeypatch.setattr(motion_artwork, "_run_ffmpeg", fake_run)
    with pytest.raises(RuntimeError, match="WebP encoder unavailable"):
        motion_artwork.create_animated_cover(
            123, "us", tmp_path, ffmpeg="ffmpeg", ffprobe="ffprobe"
        )

    master = tmp_path / "cover-animated-original.mp4"
    assert master.is_file()
    assert master.read_bytes() == b"original video master" * 100
    assert not (tmp_path / "cover-animated.webp").exists()
    assert not (tmp_path / "cover-animated.gif").exists()


def test_existing_animated_sidecar_is_never_overwritten(monkeypatch, tmp_path):
    existing = tmp_path / "cover-animated.gif"
    existing.write_bytes(b"manually curated animation")
    monkeypatch.setattr(
        motion_artwork,
        "_motion_hls_url",
        lambda *args: (_ for _ in ()).throw(AssertionError("should not fetch")),
    )

    result = motion_artwork.create_animated_cover(123, "us", tmp_path)

    assert result == existing
    assert existing.read_bytes() == b"manually curated animation"


def test_no_motion_artwork_leaves_album_unchanged(monkeypatch, tmp_path):
    source = tmp_path / "01 - Track.m4a"
    source.write_bytes(b"audio")
    monkeypatch.setattr(motion_artwork, "_motion_hls_url", lambda *args: None)

    result = motion_artwork.create_animated_cover(123, "us", tmp_path)

    assert result is None
    assert source.read_bytes() == b"audio"
    assert list(tmp_path.iterdir()) == [source]


def test_motion_artwork_rejects_non_https_stream_url(monkeypatch):
    monkeypatch.setattr(motion_artwork, "_apple_web_token", lambda: "token")
    payload = {
        "data": [
            {
                "id": "123",
                "attributes": {
                    "editorialVideo": {
                        "motionSquareVideo1x1": {
                            "video": "http://insecure.example/video.m3u8"
                        }
                    }
                },
            }
        ]
    }
    monkeypatch.setattr(
        motion_artwork,
        "_request_bytes",
        lambda *args, **kwargs: json.dumps(payload).encode(),
    )

    assert motion_artwork._motion_hls_url(123, "us") is None


def test_animation_validation_rejects_single_frame(monkeypatch, tmp_path):
    target = tmp_path / "cover-animated.webp"
    target.write_bytes(b"x" * 200)

    class Result:
        stdout = json.dumps(
            {
                "streams": [{"codec_name": "webp", "width": 512, "height": 512}],
                "frames": [{"media_type": "video"}],
            }
        )

    monkeypatch.setattr(
        motion_artwork.subprocess, "run", lambda *args, **kwargs: Result()
    )

    with pytest.raises(RuntimeError, match="at least two"):
        motion_artwork._validate_animation("ffprobe", target, "webp")


def test_request_bytes_retries_temporary_apple_server_errors(monkeypatch):
    calls = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self, size):
            return b"apple response"

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, timeout))
        if len(calls) == 1:
            raise HTTPError(
                request.full_url, 503, "temporarily unavailable", Message(), None
            )
        return Response()

    monkeypatch.setattr(motion_artwork, "urlopen", fake_urlopen)
    monkeypatch.setattr(motion_artwork.time, "sleep", lambda delay: None)

    result = motion_artwork._request_bytes("https://music.apple.com/test")

    assert result == b"apple response"
    assert len(calls) == 2


def test_select_highest_quality_h264_hls_variant(monkeypatch):
    playlist = """#EXTM3U
#EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=640x640,CODECS="avc1.4d401f,mp4a.40.2"
low/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=9000000,RESOLUTION=2160x2160,CODECS="hvc1.1.6.L153"
hevc/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=5000000,RESOLUTION=1440x1440,CODECS="avc1.640028"
high/index.m3u8
"""
    monkeypatch.setattr(
        motion_artwork, "_request_bytes", lambda url: playlist.encode("utf-8")
    )

    result = motion_artwork._select_highest_quality_hls_variant(
        "https://cdn.apple.com/motion/master.m3u8"
    )

    assert result == "https://cdn.apple.com/motion/high/index.m3u8"


def test_ffmpeg_animation_conversion_has_reasonable_processing_timeout(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))

    monkeypatch.setattr(motion_artwork.subprocess, "run", fake_run)

    motion_artwork._run_ffmpeg(["ffmpeg", "-version"])

    assert len(calls) == 1
    assert calls[0][1]["timeout"] == 600


def test_animated_cover_reports_progress_stages(monkeypatch, tmp_path):
    monkeypatch.setattr(
        motion_artwork,
        "_motion_hls_url",
        lambda *args: "https://cdn.apple.com/motion.m3u8",
    )
    monkeypatch.setattr(
        motion_artwork, "_select_highest_quality_hls_variant", lambda url: url
    )
    monkeypatch.setattr(motion_artwork, "_validate_source_video", lambda *args: None)

    def fake_run(command):
        Path(command[-1]).write_bytes(b"generated animated image" * 100)

    monkeypatch.setattr(motion_artwork, "_run_ffmpeg", fake_run)
    monkeypatch.setattr(motion_artwork, "_validate_animation", lambda *args: None)
    progress = []

    result = motion_artwork.create_animated_cover(
        123,
        "us",
        tmp_path,
        ffmpeg="ffmpeg",
        ffprobe="ffprobe",
        progress_fn=progress.append,
    )

    assert result == tmp_path / "cover-animated.webp"
    assert progress == [
        "Getting animated cover details from Apple Music…",
        "Getting animated cover video from Apple Music…",
        "Converting animated cover… this can take several minutes.",
        "Validating and saving animated cover…",
    ]


def test_existing_album_local_original_is_reused_and_validated(monkeypatch, tmp_path):
    source = tmp_path / "cover-animated-original.mp4"
    source.write_bytes(b"existing original video" * 100)
    monkeypatch.setattr(
        motion_artwork,
        "_motion_hls_url",
        lambda *args: "https://cdn.apple.com/motion.m3u8",
    )
    monkeypatch.setattr(
        motion_artwork, "_select_highest_quality_hls_variant", lambda url: url
    )
    validations = []
    monkeypatch.setattr(
        motion_artwork,
        "_validate_source_video",
        lambda *args: validations.append(args),
    )

    result = motion_artwork._retrieve_source_video(
        "ffmpeg", "ffprobe", "https://cdn.apple.com/motion.m3u8", tmp_path, 123, "us"
    )

    assert result == source
    assert len(validations) == 1
    assert source.read_bytes() == b"existing original video" * 100


def test_legacy_cached_original_is_moved_into_album(monkeypatch, tmp_path):
    from apit.store import dependencies

    app_data = tmp_path / "app-data"
    legacy = app_data / "MotionArtworkCache" / "apple-motion-us-123.mp4"
    legacy.parent.mkdir(parents=True)
    legacy.write_bytes(b"legacy original video" * 100)
    monkeypatch.setattr(dependencies, "app_data_directory", lambda: app_data)
    monkeypatch.setattr(motion_artwork, "_validate_source_video", lambda *args: None)

    result = motion_artwork._retrieve_source_video(
        "ffmpeg",
        "ffprobe",
        "https://cdn.apple.com/motion.m3u8",
        tmp_path / "album",
        123,
        "us",
    )

    assert result == tmp_path / "album" / "cover-animated-original.mp4"
    assert result.is_file()
    assert not legacy.exists()


def test_source_video_validation_probes_and_decodes_the_original(monkeypatch, tmp_path):
    source = tmp_path / "cover-animated-original.mp4"
    source.write_bytes(b"video" * 300)
    calls = []

    class Result:
        stdout = json.dumps(
            {
                "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2"},
                "streams": [{"codec_type": "video", "width": 1080, "height": 1080}],
            }
        )

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return Result()

    monkeypatch.setattr(motion_artwork.subprocess, "run", fake_run)

    motion_artwork._validate_source_video("ffprobe", "ffmpeg", source)

    assert len(calls) == 2
    assert calls[0][0][0] == "ffprobe"
    assert calls[0][1]["timeout"] == 30
    assert calls[1][0][0] == "ffmpeg"
    assert calls[1][1]["timeout"] == 600
    assert calls[1][0][-3:] == ["-f", "null", "-"]


def test_existing_animated_sidecar_also_moves_legacy_original_into_album(
    monkeypatch, tmp_path
):
    from apit.store import dependencies

    sidecar = tmp_path / "cover-animated.webp"
    sidecar.write_bytes(b"existing animation")
    app_data = tmp_path / "app-data"
    legacy = app_data / "MotionArtworkCache" / "apple-motion-us-123.mp4"
    legacy.parent.mkdir(parents=True)
    legacy.write_bytes(b"legacy original video" * 100)
    monkeypatch.setattr(dependencies, "app_data_directory", lambda: app_data)
    monkeypatch.setattr(
        motion_artwork,
        "_motion_hls_url",
        lambda *args: (_ for _ in ()).throw(AssertionError("should not fetch")),
    )

    result = motion_artwork.create_animated_cover(123, "us", tmp_path)

    original = tmp_path / "cover-animated-original.mp4"
    assert result == sidecar
    assert original.is_file()
    assert original.read_bytes() == b"legacy original video" * 100
    assert not legacy.exists()


def test_existing_animated_webp_keeps_the_agreed_filename(monkeypatch, tmp_path):
    existing = tmp_path / "cover-animated.webp"
    existing.write_bytes(b"existing animated image")
    monkeypatch.setattr(
        motion_artwork,
        "_motion_hls_url",
        lambda *args: (_ for _ in ()).throw(AssertionError("should not fetch")),
    )

    result = motion_artwork.create_animated_cover(123, "us", tmp_path)

    assert result == existing
    assert existing.read_bytes() == b"existing animated image"
