// static/js/dashboard.js

function likePost(postId){

    fetch("/like-post",{

        method:"POST",

        headers:{
            "Content-Type":"application/json"
        },

        body:JSON.stringify({
            post_id:postId
        })

    })

    .then(res=>res.json())

    .then(data=>{

        const likes=document.getElementById(
            "likes-"+postId
        );

        if(likes){

            likes.innerText=data.likes;

        }

        const heart=document.getElementById(
            "heart-"+postId
        );

        const likeBtn=heart?.closest(".like-btn");

        if(heart && likeBtn){

            likeBtn.classList.toggle(
                "liked",
                data.liked
            );

        }

    });

}

function sharePost(postId){

    const url=
        window.location.origin+
        "/post/"+postId;

    navigator.clipboard
        .writeText(url)
        .then(()=>showToast("🔗 Link copied!"));

}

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

const currentImage={};

function nextImage(postId){

    const images=document.querySelectorAll(
        ".post-"+postId
    );

    if(images.length<=1) return;

    currentImage[postId] ??= 0;

    images[currentImage[postId]].style.display="none";

    currentImage[postId]=
        (currentImage[postId]+1)%images.length;

    images[currentImage[postId]].style.display="block";

}

function prevImage(postId){

    const images=document.querySelectorAll(
        ".post-"+postId
    );

    if(images.length<=1) return;

    currentImage[postId] ??= 0;

    images[currentImage[postId]].style.display="none";

    currentImage[postId]=
        (currentImage[postId]-1+images.length)%images.length;

    images[currentImage[postId]].style.display="block";

}

document.addEventListener("DOMContentLoaded",()=>{

    lucide.createIcons();

    const mobileNav=document.querySelector(".mobile-nav");

    const scrollContainer=document.querySelector(".center-column");

    if(!mobileNav || !scrollContainer) return;

    let lastScroll=0;

    scrollContainer.addEventListener("scroll",()=>{

        const current=scrollContainer.scrollTop;

        mobileNav.classList.toggle(

            "mobile-nav-hidden",

            current>lastScroll && current>50

        );

        lastScroll=current;

    },{

        passive:true

    });

});
