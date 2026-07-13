// ======================================================
// LIONEX CREATE PAGE
// ======================================================

const mediaInput =
document.getElementById("mediaInput");

const browseButton =
document.getElementById("browseButton");

const uploadZone =
document.getElementById("uploadZone");

const previewContainer =
document.getElementById("previewContainer");

const selectedCount =
document.getElementById("selectedCount");

const uploadTitle =
document.getElementById("uploadTitle");

const uploadSubtitle =
document.getElementById("uploadSubtitle");

const uploadHint =
document.getElementById("uploadHint");

const mediaTypeInput =
document.getElementById("mediaType");

const videoTypeInput =
document.getElementById("videoType");

const cards =
document.querySelectorAll(".content-card");

let currentMode = "image";


// ======================================================
// BROWSE BUTTON
// ======================================================

browseButton.onclick = () => {

    mediaInput.click();

};


// ======================================================
// CONTENT TYPE SWITCHING
// ======================================================

cards.forEach(card => {

    card.onclick = () => {

        cards.forEach(c =>
            c.classList.remove("active")
        );

        card.classList.add("active");

        currentMode =
            card.dataset.type;

        mediaTypeInput.value =
            currentMode;

        if(currentMode === "image"){

            mediaInput.accept =
                "image/*";

            mediaInput.multiple =
                true;

            uploadTitle.innerText =
                "Upload Images";

            uploadSubtitle.innerText =
                "Drag & Drop images here";

            uploadHint.innerText =
                "Supports PNG JPG JPEG WEBP";

            videoTypeInput.value =
                "";

        }


        if(currentMode === "video"){

            mediaInput.accept =
                "video/mp4,video/webm,video/quicktime,video/x-matroska";

            mediaInput.multiple =
                false;

            uploadTitle.innerText =
                "Upload Feed Video";

            uploadSubtitle.innerText =
                "16:9 Feed Video";

            uploadHint.innerText =
                "MP4 MOV WEBM MKV";

            videoTypeInput.value =
                "feed";

        }


        if(currentMode === "reel"){

            mediaInput.accept =
                "video/mp4,video/webm,video/quicktime";

            mediaInput.multiple =
                false;

            uploadTitle.innerText =
                "Upload Reel";

            uploadSubtitle.innerText =
                "9:16 Vertical Video";

            uploadHint.innerText =
                "MP4 MOV";

            videoTypeInput.value =
                "reel";

        }

        previewContainer.innerHTML = "";

        selectedCount.innerText = "0";

        mediaInput.value = "";

    };

});

// ======================================================
// DRAG & DROP
// ======================================================

uploadZone.addEventListener("dragover", (e)=>{

    e.preventDefault();

    uploadZone.classList.add("dragover");

});

uploadZone.addEventListener("dragleave", ()=>{

    uploadZone.classList.remove("dragover");

});

uploadZone.addEventListener("drop", (e)=>{

    e.preventDefault();

    uploadZone.classList.remove("dragover");

    mediaInput.files = e.dataTransfer.files;

    previewFiles(mediaInput.files);

});

mediaInput.addEventListener("change", ()=>{

    previewFiles(mediaInput.files);

});


// ======================================================
// PREVIEW FILES
// ======================================================

function previewFiles(files){

    previewContainer.innerHTML="";

    selectedCount.innerText=files.length;

    Array.from(files).forEach(file=>{

        if(currentMode==="image"){

            previewImage(file);

        }

        else{

            previewVideo(file);

        }

    });

}


// ======================================================
// IMAGE PREVIEW
// ======================================================

function previewImage(file){

    const reader=new FileReader();

    reader.onload=function(e){

        const card=document.createElement("div");

        card.className="preview-card";

        card.innerHTML=`

            <img src="${e.target.result}">

            <div class="preview-details">

                <div class="preview-title">

                    ${file.name}

                </div>

                <div class="preview-meta">

                    ${formatSize(file.size)}

                </div>

            </div>

        `;

        previewContainer.appendChild(card);

    };

    reader.readAsDataURL(file);

}


// ======================================================
// VIDEO / REEL PREVIEW
// ======================================================

function previewVideo(file){

    const url=URL.createObjectURL(file);

    const card=document.createElement("div");

    card.className="preview-card";

    const wrapper=currentMode==="reel"
        ? "reel-preview"
        : "feed-preview";

    card.innerHTML=`

        <div class="${wrapper}">

            <video

                src="${url}"

                controls

                preload="metadata">

            </video>

        </div>

        <div class="preview-details">

            <div class="preview-title">

                ${file.name}

            </div>

            <div class="preview-meta">

                ${formatSize(file.size)}

            </div>

        </div>

    `;

    previewContainer.appendChild(card);

}


// ======================================================
// FILE SIZE
// ======================================================

function formatSize(bytes){

    if(bytes<1024){

        return bytes+" B";

    }

    if(bytes<1024*1024){

        return (bytes/1024).toFixed(1)+" KB";

    }

    if(bytes<1024*1024*1024){

        return (bytes/1024/1024).toFixed(1)+" MB";

    }

    return (bytes/1024/1024/1024).toFixed(2)+" GB";

}
