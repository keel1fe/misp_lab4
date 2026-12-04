// Небольшие клиентские улучшения без дополнительной бизнес-логики.
document.addEventListener("DOMContentLoaded", () => {
    const titleInput = document.querySelector('input[name="title"]');
    if (titleInput) {
        titleInput.addEventListener("input", () => {
            titleInput.classList.toggle("is-valid", titleInput.value.trim().length > 0);
        });
    }
});
