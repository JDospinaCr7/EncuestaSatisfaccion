document.addEventListener('DOMContentLoaded', () => {
    initSenaCarousel();
    initPasswordToggle();

    // Soporta tanto submit de formulario como clic directo en botón si existe
    const loginForm = document.getElementById('loginForm') || document.querySelector('form');
    const btnIngresar = document.getElementById('btn_ingresar_sistema');

    if (loginForm) {
        loginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            if (typeof realizarLogin === 'function') {
                realizarLogin(e);
            } else {
                gestionarInicioSesion(e);
            }
        });
    } else if (btnIngresar) {
        btnIngresar.addEventListener('click', gestionarInicioSesion);
    }

    window.addEventListener('pageshow', () => {
        ocultarLoaderSena();
    });
});

// ================= MÓDULO DE CARGA SENA =================
function mostrarLoaderSena() {
    const loader = document.getElementById('sena-login-loader');
    const spinner = document.getElementById('spinner');
    const btnIngresar = document.getElementById('btn_ingresar_sistema');

    if (loader) {
        loader.classList.add('is-visible');
        loader.setAttribute('aria-hidden', 'false');
    }
    if (spinner) {
        spinner.style.display = 'block';
    }
    if (btnIngresar) {
        btnIngresar.disabled = true;
    }
}

function ocultarLoaderSena() {
    const loader = document.getElementById('sena-login-loader');
    const spinner = document.getElementById('spinner');
    const btnIngresar = document.getElementById('btn_ingresar_sistema');

    if (loader) {
        loader.classList.remove('is-visible');
        loader.setAttribute('aria-hidden', 'true');
    }
    if (spinner) {
        spinner.style.display = 'none';
    }
    if (btnIngresar) {
        btnIngresar.disabled = false;
    }
}

// ================= CARRUSEL INSTITUCIONAL SENA =================
function initSenaCarousel() {
    const slides = Array.from(document.querySelectorAll('.sena-slide'));
    const dotsContainer = document.getElementById('senaCarouselDots');
    const tagEl = document.getElementById('senaSlideTag');
    const titleEl = document.getElementById('senaSlideTitle');
    const descEl = document.getElementById('senaSlideDesc');
    const prevBtn = document.getElementById('senaPrevBtn');
    const nextBtn = document.getElementById('senaNextBtn');

    if (!slides.length || !dotsContainer) return;

    let currentIndex = 0;
    let timer = null;

    dotsContainer.innerHTML = '';
    slides.forEach((_, idx) => {
        const dot = document.createElement('button');
        dot.type = 'button';
        dot.className = 'sena-dot' + (idx === 0 ? ' active' : '');
        dot.setAttribute('aria-label', `Ir a imagen ${idx + 1}`);
        dot.addEventListener('click', () => {
            showSlide(idx);
            restartTimer();
        });
        dotsContainer.appendChild(dot);
    });

    const dots = Array.from(document.querySelectorAll('.sena-dot'));

    function showSlide(index) {
        slides[currentIndex].classList.remove('active');
        if (dots[currentIndex]) dots[currentIndex].classList.remove('active');

        currentIndex = (index + slides.length) % slides.length;

        const activeSlide = slides[currentIndex];
        activeSlide.classList.add('active');
        if (dots[currentIndex]) dots[currentIndex].classList.add('active');

        if (tagEl) tagEl.textContent = activeSlide.dataset.tag || '';
        if (titleEl) titleEl.textContent = activeSlide.dataset.title || '';
        if (descEl) descEl.textContent = activeSlide.dataset.desc || '';
    }

    function nextSlide() {
        showSlide(currentIndex + 1);
    }

    function prevSlide() {
        showSlide(currentIndex - 1);
    }

    function restartTimer() {
        clearInterval(timer);
        timer = setInterval(nextSlide, 5000);
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            nextSlide();
            restartTimer();
        });
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            prevSlide();
            restartTimer();
        });
    }

    restartTimer();
}

// ================= MOSTRAR / OCULTAR CONTRASEÑA =================
function initPasswordToggle() {
    const toggleBtn = document.getElementById('togglePasswordBtn');
    const passwordInput = document.getElementById('password');

    if (toggleBtn && passwordInput) {
        toggleBtn.addEventListener('click', () => {
            togglePassword();
        });
    }
}

function togglePassword() {
    const input = document.getElementById('password');
    const icon = document.getElementById('eye-icon') || document.querySelector('#togglePasswordBtn i');
    if (!input) return;

    if (input.type === 'password') {
        input.type = 'text';
        if (icon) {
            icon.classList.remove('fa-eye');
            icon.classList.add('fa-eye-slash');
        }
    } else {
        input.type = 'password';
        if (icon) {
            icon.classList.remove('fa-eye-slash');
            icon.classList.add('fa-eye');
        }
    }
}

// ================= GESTIÓN DE INICIO DE SESIÓN =================
async function gestionarInicioSesion(e) {
    if (e && typeof e.preventDefault === 'function') {
        e.preventDefault();
    }

    const inputCedula = document.getElementById('cedula_input') || document.getElementById('usuario');
    const cedula = inputCedula ? inputCedula.value.trim() : '';

    if (!cedula) {
        alert("Por favor, ingrese un número de cédula o usuario.");
        return;
    }

    if (cedula.length > 20) {
        alert("El usuario o cédula no debe superar los 20 caracteres.");
        return;
    }

    mostrarLoaderSena();

    try {
        const response = await fetch(`/buscar_aprendiz?cedula=${encodeURIComponent(cedula)}`);
        const data = await response.json();

        if (data.encontrado) {
            sessionStorage.setItem('cedula_busqueda', cedula);
            const est = (data.datos && (data.datos.estudiante || data.datos)) || {};
            const nombre = est.NOMBRE_COMPLETO || est.NOMBRE || est.nombre || 'Aprendiz';
            sessionStorage.setItem('nombre_aprendiz', nombre);

            window.location.href = data.redirect || "index.html";
        } else {
            ocultarLoaderSena();
            alert("Cédula no se encuentra en la base de datos.");
        }
    } catch (err) {
        console.error("Error en la conexión:", err);
        ocultarLoaderSena();
        alert("Error de conexión con el servidor.");
    }
}