/**
 * mascota3d.js - Controlador Principal del Modelo 3D con Three.js
 */

class Mascota3D {
    constructor(contenedorId) {
        this.contenedor = document.getElementById(contenedorId);
        if (!this.contenedor) return;

        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.model = null;
        this.mixer = null;
        this.animationsMap = new Map();
        this.currentAction = null;
        this.clock = new THREE.Clock();

        this.init();
    }

    init() {
        this.scene = new THREE.Scene();

        const width = this.contenedor.clientWidth;
        const height = this.contenedor.clientHeight;
        this.camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
        this.camera.position.set(0, 1.4, 3.2);

        this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        this.renderer.setSize(width, height);
        this.renderer.setPixelRatio(window.devicePixelRatio);
        this.renderer.outputEncoding = THREE.sRGBEncoding;
        
        const canvasAnterior = this.contenedor.querySelector('canvas');
        if (canvasAnterior) canvasAnterior.remove();
        this.renderer.domElement.id = 'webgl-canvas';
        this.contenedor.appendChild(this.renderer.domElement);

        const ambientLight = new THREE.AmbientLight(0xffffff, 1.2);
        this.scene.add(ambientLight);

        const directionalLight = new THREE.DirectionalLight(0xffffff, 1.8);
        directionalLight.position.set(5, 10, 7);
        this.scene.add(directionalLight);

        const pointLight = new THREE.PointLight(0x00ffcc, 1.5, 10);
        pointLight.position.set(0, 1.5, 1);
        this.scene.add(pointLight);

        const loader = new THREE.GLTFLoader();
        loader.load(
            '/static/modelos/mascota-sena.glb',
            (gltf) => {
                this.model = gltf.scene;
                this.scene.add(this.model);
                this.model.position.set(0, -0.5, 0);

                if (gltf.animations && gltf.animations.length > 0) {
                    this.mixer = new THREE.AnimationMixer(this.model);
                    gltf.animations.forEach((clip) => {
                        this.animationsMap.set(clip.name.toLowerCase(), this.mixer.clipAction(clip));
                    });
                    this.reproducirAnimacion('idle', true);
                }
                this.animate();
            },
            undefined,
            (error) => {
                console.warn("Modelo 3D no encontrado o cargando de respaldo.", error);
            }
        );

        window.addEventListener('resize', () => this.onWindowResize());
    }

    reproducirAnimacion(nombre, loop = true, duracionFade = 0.5) {
        if (!this.mixer || this.animationsMap.size === 0) return;
        const nombreLower = nombre.toLowerCase();
        let action = this.animationsMap.get(nombreLower);
        if (!action) action = this.animationsMap.values().next().value;

        if (action) {
            if (this.currentAction && this.currentAction !== action) {
                this.currentAction.fadeOut(duracionFade);
            }
            action.reset().fadeIn(duracionFade);
            action.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce);
            if (!loop) action.clampWhenFinished = true;
            action.play();
            this.currentAction = action;
        }
    }

    animate() {
        requestAnimationFrame(() => this.animate());
        const delta = this.clock.getDelta();
        if (this.mixer) this.mixer.update(delta);
        if (this.renderer && this.scene && this.camera) {
            this.renderer.render(this.scene, this.camera);
        }
    }

    onWindowResize() {
        if (!this.contenedor || !this.renderer || !this.camera) return;
        const width = this.contenedor.clientWidth;
        const height = this.contenedor.clientHeight;
        this.camera.aspect = width / height;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(width, height);
    }

    saludar() { this.reproducirAnimacion('saludar', false); }
    hablar(texto) { this.reproducirAnimacion('hablar', true); this.mostrarMensaje(texto); }
    pensar() { this.reproducirAnimacion('pensar', true); }
    celebrar() { this.reproducirAnimacion('celebrar', false); }
    errorAnim() { this.reproducirAnimacion('error', false); }
    idle() { this.reproducirAnimacion('idle', true); }

    mostrarMensaje(texto) {
        const globo = document.getElementById('mascota_texto');
        if (globo) {
            globo.innerHTML = texto;
            globo.style.display = 'block';
        }
    }

    ocultar() {
        const container = document.getElementById('mascota-flotante-container');
        if (container) container.classList.add('oculto');
    }

    mostrar() {
        const container = document.getElementById('mascota-flotante-container');
        if (container) container.classList.remove('oculto');
    }
}

let mascota;
document.addEventListener('DOMContentLoaded', () => {
    if (typeof THREE === 'undefined') {
        const scriptThree = document.createElement('script');
        scriptThree.src = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';
        scriptThree.onload = () => {
            const scriptLoader = document.createElement('script');
            scriptLoader.src = 'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js';
            scriptLoader.onload = () => { mascota = new Mascota3D('mascota-3d-view'); };
            document.head.appendChild(scriptLoader);
        };
        document.head.appendChild(scriptThree);
    } else {
        mascota = new Mascota3D('mascota-3d-view');
    }
});