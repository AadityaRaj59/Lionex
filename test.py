
from pathlib import Path
from datetime import datetime
import shutil

path = Path("static/css/dashboard.css")
css = path.read_text(encoding="utf-8")

old = """.post-media{
    width:100%;
    max-height:520px;

    overflow:hidden;
    border-radius:24px;
    background:#000;

    display:flex;
    align-items:center;
    justify-content:center;
}"""

new = """.post-media{
    position:relative;
    width:100%;
    max-height:70vh;
    min-height:0;
    overflow:hidden;
    border-radius:24px;
    background:#000;
    display:flex;
    align-items:center;
    justify-content:center;
}

.post-media.carousel{
    height:auto;
    min-height:0;
}

.post-media.carousel .carousel-image{
    width:100%;
    height:auto;
    max-height:70vh;
    object-fit:contain;
    object-position:center;
    flex:0 0 100%;
}

.post-media.carousel .carousel-btn{
    position:absolute;
    top:50%;
    transform:translateY(-50%);
    z-index:2;
}

.post-media.carousel .carousel-btn.left{
    left:12px;
}

.post-media.carousel .carousel-btn.right{
    right:12px;
}"""

if css.count(old) != 1:
    raise SystemExit(
        "Could not uniquely find the desktop .post-media rule. "
        "No changes made."
    )

backup = path.with_name(
    path.name + ".bak-" + datetime.now().strftime("%Y%m%d-%H%M%S")
)
shutil.copy2(path, backup)
path.write_text(css.replace(old, new, 1), encoding="utf-8")

print("Desktop carousel CSS updated.")
print("Backup:", backup)

