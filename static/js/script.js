// Wishlist toggle
document.querySelectorAll('.wishlist').forEach(icon => {
    icon.addEventListener('click', () => {
        icon.classList.toggle('bi-heart');        
        icon.classList.toggle('bi-heart-fill');   
        icon.classList.toggle('text-danger');     
    });
});
