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

    card.addEventListener("click", () => {

        // ==========================================
        // Active Card
        // ==========================================

        cards.forEach(c =>
            c.classList.remove("active")
        );

        card.classList.add("active");

        // ==========================================
        // Current Mode
        // ==========================================

        currentMode = card.dataset.type;

        mediaTypeInput.value = currentMode;

        // ==========================================
        // Reset UI
        // ==========================================

        mediaInput.value = "";

        previewContainer.innerHTML = "";

        selectedCount.innerText = "0";

        uploadZone.classList.remove("dragover");

        // ==========================================
        // IMAGE
        // ==========================================

        if (currentMode === "image") {

            mediaInput.name = "images";

            mediaInput.accept =
                "image/png,image/jpeg,image/jpg,image/webp,image/gif";

            mediaInput.multiple = true;

            uploadTitle.innerText =
                "Upload Images";

            uploadSubtitle.innerText =
                "Drag & Drop images here";

            uploadHint.innerText =
                "PNG • JPG • JPEG • WEBP • GIF";

            videoTypeInput.value = "";

        }

        // ==========================================
        // FEED VIDEO
        // ==========================================

        else if (currentMode === "video") {

            mediaInput.name = "video";

            mediaInput.accept =
                ".mp4,.mov,.mkv,.webm";

            mediaInput.multiple = false;

            uploadTitle.innerText =
                "Upload Feed Video";

            uploadSubtitle.innerText =
                "16:9 Horizontal Video";

            uploadHint.innerText =
                "MP4 • MOV • MKV • WEBM";

            videoTypeInput.value =
                "feed";

        }

        // ==========================================
        // REEL
        // ==========================================

        else if (currentMode === "reel") {

            mediaInput.name = "video";

            mediaInput.accept =
                ".mp4,.mov,.webm";

            mediaInput.multiple = false;

            uploadTitle.innerText =
                "Upload Reel";

            uploadSubtitle.innerText =
                "9:16 Vertical Reel";

            uploadHint.innerText =
                "MP4 • MOV • WEBM";

            videoTypeInput.value =
                "reel";

        }

        // ==========================================
        // FUTURE CONTENT TYPES
        // ==========================================

        /*
        else if(currentMode === "ai-image"){

        }

        else if(currentMode === "ai-video"){

        }

        */

    });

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

// ======================================================
// FORM SUBMIT
// ======================================================

const form =
document.getElementById("postForm");

const progressBox =
document.getElementById("uploadProgress");

const progressFill =
document.getElementById("progressFill");

const progressText =
document.getElementById("progressPercent");

const progressStatus =
document.getElementById("progressStatus");

const successBox =
document.getElementById("successBox");


form.addEventListener("submit",function(e){

    e.preventDefault();

    const formData = new FormData(form);

    let endpoint="/create-post";

    if(currentMode==="video"){

        endpoint="/upload-video";

        formData.set(
            "video_type",
            "feed"
        );

    }

    if(currentMode==="reel"){

        endpoint="/upload-video";

        formData.set(
            "video_type",
            "reel"
        );

    }

    uploadFile(endpoint,formData);

});



// ======================================================
// AJAX UPLOAD
// ======================================================

function uploadFile(url,data){

    progressBox.classList.remove("hidden");

    progressFill.style.width="0%";

    progressText.innerHTML="0%";

    progressStatus.innerHTML="Preparing upload...";

    const xhr=new XMLHttpRequest();

    xhr.open("POST",url,true);

    xhr.upload.onprogress=function(e){

        if(e.lengthComputable){

            const percent=Math.round(
                (e.loaded/e.total)*100
            );

            progressFill.style.width=
                percent+"%";

            progressText.innerHTML=
                percent+"%";

            progressStatus.innerHTML=
                "Uploading...";

        }

    };

    xhr.onload=function(){

        if(xhr.status===200){

            progressFill.style.width="100%";

            progressText.innerHTML="100%";

            progressStatus.innerHTML=
                "Upload completed.";

            successBox.classList.remove(
                "hidden"
            );

            setTimeout(()=>{

                window.location="/dashboard";

            },1800);

        }

        else{

            progressStatus.innerHTML=
                "Upload failed.";

            alert("Upload failed.");

        }

    };

    xhr.onerror=function(){

        progressStatus.innerHTML=
            "Network error.";

        alert("Network Error");

    };

    xhr.send(data);

}



// ======================================================
// CLICK ANYWHERE TO BROWSE
// ======================================================

uploadZone.addEventListener("click",()=>{

    mediaInput.click();

});



// ======================================================
// ESC KEY
// ======================================================

document.addEventListener("keydown",e=>{

    if(e.key==="Escape"){

        previewContainer.innerHTML="";

        mediaInput.value="";

        selectedCount.innerHTML="0";

    }

});



// ======================================================
// READY
// ======================================================

console.log(
    "Lionex Creator Studio Loaded"
);

// ======================================================
// LUCIDE
// ======================================================

lucide.createIcons();
