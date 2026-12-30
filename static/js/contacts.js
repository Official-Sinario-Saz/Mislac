const search = document.querySelector('.search');
search?.addEventListener('input', () => {
    const query = search.value.trim().toLowerCase();
    document.querySelectorAll('.user-list a').forEach(link => {
        link.parentElement.hidden = !link.textContent.trim().slice(1).toLowerCase().includes(query);
    });
});
