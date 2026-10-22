// static/js/dashboard.js

function showToast(message){

    const toast=document.getElementById("toast");

    if(!toast) return;

    toast.innerText=message;

    toast.classList.add("show");

    setTimeout(()=>{

        toast.classList.remove("show");

    },2000);

}

function sendRequest(username){

    fetch("/send-request",{

        method:"POST",

        headers:{
            "Content-Type":"application/json"
        },

        body:JSON.stringify({

            to:username

        })

    })

    .then(res=>res.json())

    .then(data=>{

        if(data.status==="sent"){

            showToast("Request Sent");

        }

    });

}


const currentImage = {};

function getPostImages(postId) {
    return document.querySelectorAll(
        ".post-" + postId + ".carousel-image"
    );
}

function showPostImage(postId, nextIndex) {
    const images = getPostImages(postId);

    if (images.length === 0) return;

    // Keep the index within the valid range.
    const index = ((nextIndex % images.length) + images.length) % images.length;

    // Hide every image first to prevent multiple visible images.
    images.forEach((image, i) => {
        image.style.display = i === index ? "block" : "none";
    });

    currentImage[postId] = index;
}

function nextImage(postId) {
    const images = getPostImages(postId);

    if (images.length <= 1) return;

    const index = currentImage[postId] ?? 0;
    showPostImage(postId, index + 1);
}

function prevImage(postId) {
    const images = getPostImages(postId);

    if (images.length <= 1) return;

    const index = currentImage[postId] ?? 0;
    showPostImage(postId, index - 1);
}

