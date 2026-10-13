
from pathlib import Path
from datetime import datetime
import shutil

path = Path("run.py")
source = path.read_text(encoding="utf-8")

start_marker = '@app.route("/create-post", methods=["POST"])'
end_marker = '@app.route("/generate-ai-post", methods=["POST"])'

if source.count(start_marker) != 1 or source.count(end_marker) != 1:
    raise SystemExit("ABORTED: expected route markers were not unique.")

start = source.index(start_marker)
end = source.index(end_marker, start)

if end <= start:
    raise SystemExit("ABORTED: invalid route boundaries.")

new_route = '''@app.route("/create-post", methods=["POST"])
@limiter.limit("5 per minute")
def create_post():
    if "user" not in session:
        return redirect(url_for("login"))

    content = request.form.get("content", "").strip()
    images = request.files.getlist("images")

    # Ignore empty file fields, but reject excessive real uploads.
    images = [f for f in images if f and f.filename]
    if len(images) > 4:
        return "Maximum 4 images per post", 400

    # Validate and normalize every image before creating the post.
    normalized = []
    allowed_formats = {"JPEG", "PNG", "WEBP"}

    try:
        for uploaded in images:
            uploaded.stream.seek(0)

            with Image.open(uploaded.stream) as image:
                detected_format = image.format
                if detected_format not in allowed_formats:
                    return "Only JPEG, PNG, and WebP images are allowed", 400

                if image.width < 1 or image.height < 1:
                    return "Invalid image dimensions", 400

                if image.width * image.height > 20_000_000:
                    return "Image dimensions exceed the allowed limit", 400

                image.verify()

            uploaded.stream.seek(0)
            with Image.open(uploaded.stream) as image:
                image.load()
                output = __import__("io").BytesIO()

                if detected_format == "JPEG":
                    image.convert("RGB").save(
                        output, format="JPEG", quality=88, optimize=True
                    )
                    ext = "jpg"
                elif detected_format == "PNG":
                    image.save(output, format="PNG", optimize=True)
                    ext = "png"
                else:
                    image.save(
                        output, format="WEBP", quality=88, method=4
                    )
                    ext = "webp"

                data = output.getvalue()
                if len(data) > 10 * 1024 * 1024:
                    return "Processed image exceeds 10 MB", 400

                normalized.append((data, ext))

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
    ):
        return "Invalid or unsupported image", 400

    username = session["user"]
    posts_folder = Path(app.config["UPLOAD_FOLDER"]) / username / "posts"
    posts_folder.mkdir(parents=True, exist_ok=True)

    # Prepare unpredictable filenames and temporary files.
    prepared = []
    for data, ext in normalized:
        filename = f"{secrets.token_hex(16)}.{ext}"
        final_path = posts_folder / filename
        temp_path = posts_folder / f".{filename}.tmp"
        prepared.append((data, filename, temp_path, final_path))

    conn = None
    created_files = []

    try:
        for data, filename, temp_path, final_path in prepared:
            with open(temp_path, "xb") as output_file:
                output_file.write(data)

        conn = db()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO posts (author, username, content)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (username, username, content),
        )
        post_id = cursor.fetchone()["id"]

        for data, filename, temp_path, final_path in prepared:
            os.replace(temp_path, final_path)
            created_files.append(final_path)

            conn.execute(
                """
                INSERT INTO post_images (post_id, image_path)
                VALUES (%s, %s)
                """,
                (post_id, f"{username}/posts/{filename}"),
            )

        conn.commit()

    except Exception:
        if conn is not None:
            conn.rollback()

        for final_path in created_files:
            final_path.unlink(missing_ok=True)

        raise

    finally:
        if conn is not None:
            conn.close()

        for _, _, temp_path, _ in prepared:
            temp_path.unlink(missing_ok=True)

    return redirect(url_for("dashboard"))
'''

backup = path.with_name(
    f"run.py.bak-{datetime.now():%Y%m%d-%H%M%S}"
)
shutil.copy2(path, backup)

path.write_text(
    source[:start] + new_route + source[end:],
    encoding="utf-8",
)

print("Post-upload patch applied.")
print(f"Backup created: {backup}")

