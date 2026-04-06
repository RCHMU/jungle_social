// Common JS
function logout() {
    localStorage.clear();
    window.location.href = '/static/login.html';
}

document.addEventListener('DOMContentLoaded', () => {
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) logoutBtn.onclick = logout;
});