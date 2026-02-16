(function() {
    "use strict";

    // ----- 1. Date et temps réel (Hero) -----
    function updateDateTime() {
        const now = new Date();
        const options = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' };
        const formatted = now.toLocaleDateString('fr-FR', options);
        const datetimeEl = document.getElementById('live-datetime');
        if (datetimeEl) datetimeEl.textContent = formatted;
    }
    updateDateTime();
    setInterval(updateDateTime, 1000);

    // ----- 2. Barre de progression du scroll -----
    const progressBar = document.getElementById('progress-bar');
    window.addEventListener('scroll', () => {
        const winScroll = document.documentElement.scrollTop;
        const height = document.documentElement.scrollHeight - document.documentElement.clientHeight;
        const scrolled = (winScroll / height) * 100;
        progressBar.style.width = scrolled + '%';
    });

    // ----- 3. Révélation au scroll (animation) -----
    const revealElements = document.querySelectorAll('.reveal');
    function checkReveal() {
        const windowHeight = window.innerHeight;
        const revealThreshold = 100;
        revealElements.forEach(el => {
            const rect = el.getBoundingClientRect();
            if (rect.top < windowHeight - revealThreshold) {
                el.classList.add('active');
            } else {
                // Optionnel : retirer la classe si on veut réanimer en remontant ? On garde active une fois ajoutée.
                // On ne la retire pas pour éviter le clignotement.
            }
        });
    }
    window.addEventListener('scroll', checkReveal);
    window.addEventListener('resize', checkReveal);
    checkReveal(); // pour les éléments déjà visibles

    // ----- 4. Smooth scroll pour les ancres (navigation interne) -----
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href === "#") return;
            const target = document.querySelector(href);
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });

    // ----- 5. Gestion du header : changer d'opacité au scroll (optionnel) -----
    const header = document.querySelector('header');
    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            header.style.background = 'rgba(10, 59, 91, 0.9)';
        } else {
            header.style.background = 'rgba(10, 59, 91, 0.7)';
        }
    });

    // ----- 6. Petit effet : clic sur la porte (simulation espace privé) -----
    const doorIcon = document.querySelector('.door-icon');
    if (doorIcon) {
        doorIcon.addEventListener('click', (e) => {
            e.preventDefault();
            alert('Espace privé (simulation) — redirection vers l’intranet.');
            // window.location.href = 'https://interne.merizon-haiti.com';
        });
    }

    // ----- 7. Lien Merizon Media (ouverture externe) déjà en target _blank -----
    // Rien à faire de plus
})();