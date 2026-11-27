"""Shared test helpers (no app imports at module level)."""

import io


def login(app, username):
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user"] = username
    return client


def noise_jpeg(seed, size=(800, 640)):
    """A sharp, unique test photo (random noise; distinct perceptual hash)."""
    import random
    from PIL import Image

    rng = random.Random(seed)
    w, h = size[0] // 8, size[1] // 8
    small = Image.new("L", (w, h))
    small.putdata([rng.randrange(256) for _ in range(w * h)])
    image = small.resize(size, Image.Resampling.NEAREST).convert("RGB")
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=92)
    return buffer.getvalue()


def make_video(path, seconds=4):
    """Encode a short MP4 with ffmpeg's moving test pattern."""
    import subprocess
    import imageio_ffmpeg

    subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", f"testsrc2=size=960x540:rate=24:duration={seconds}",
         "-pix_fmt", "yuv420p", str(path)],
        check=True, timeout=120,
    )
    return path
