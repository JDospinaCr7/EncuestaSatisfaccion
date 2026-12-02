/**
 * home.js - Lógica consolidada y limpia (Con Asistente IA Integrado)
 */

const seccionesEncuesta = [
    { 
        id: "seccion_0", 
        titulo: "Calidad de la Formación", 
        explicacion: "11. Seleccione la opción que mejor refleje su nivel de satisfacción (1 = Insatisfecho, 2 = ni satisfecho ni insatisfecho, 3 = Satisfecho, 4 = No aplica). *", 
        preguntas: [
            "Los contenidos desarrollados fueron claros y comprensibles.", 
            "Los temas abordados fueron pertinentes para mi formación y desempeño laboral.", 
            "El proceso de formación cumplió con mis expectativas."
        ] 
    },
    { 
        id: "seccion_1", 
        titulo: "Organización de la Programación", 
        explicacion: "12. Seleccione la opción que mejor refleje su nivel de satisfacción (1 = Insatisfecho, 2 = ni satisfecho ni insatisfecho, 3 = Satisfecho, 4 = No aplica). *", 
        preguntas: [
            "La programación de las actividades de formación fue organizada y adecuada.", 
            "Los ambientes de formación estuvieron disponibles cuando fueron requeridos.", 
            "Los cambios o ajustes en las actividades de programación fueron comunicados oportunamente."
        ] 
    },
    { 
        id: "seccion_2", 
        titulo: "Atención y Servicio, Coordinación Académica y Apoyos", 
        explicacion: "13. Seleccione la opción que mejor refleje su nivel de satisfacción (1 = Insatisfecho, 2 = ni satisfecho ni insatisfecho, 3 = Satisfecho, 4 = No aplica). *", 
        preguntas: [
            "Recibí una atención amable y respetuosa por parte del personal de apoyo en coordinación académica.", 
            "Mis solicitudes fueron atendidas oportunamente.", 
            "Los canales de atención fueron adecuados y accesibles."
        ] 
    },
    { 
        id: "seccion_3", 
        titulo: "Recursos e Infraestructura", 
        explicacion: "14. Seleccione la opción que mejor refleje su nivel de satisfacción (1 = Insatisfecho, 2 = ni satisfecho ni insatisfecho, 3 = Satisfecho, 4 = No aplica). *", 
        preguntas: [
            "¿Qué tan satisfecho está con la disponibilidad de materiales e insumos para el desarrollo de las actividades de formación?", 
            "¿Qué tan satisfecho se encuentra con las condiciones físicas de los ambientes de formación?"
        ] 
    },
    {
        id: "seccion_4",
        titulo: "Recursos e Infraestructura (Áreas Comunes)",
        explicacion: "15. Califique su nivel de satisfacción con las siguientes áreas comunes del Centro de Formación. (1 = Insatisfecho, 2 = ni satisfecho ni insatisfecho, 3 = Satisfecho, 4 = No aplica) *",
        preguntas: ["Biblioteca", "Gimnasio", "Campos deportivos", "Ambiente Global", "Cafetería", "Baños"]
    },
    {
        id: "seccion_5",
        titulo: "Bienestar al Aprendiz",
        explicacion: "16. Califique cada afirmación según su nivel de satisfacción (1 = Insatisfecho, 2 = ni satisfecho ni insatisfecho, 3 = Satisfecho, 4 = No aplica) *",
        preguntas: [
            "Orientación y acompañamiento psicosocial recibido, cuando lo ha requerido.",
            "Información y acompañamiento brindado para acceder a apoyos económicos o beneficios institucionales.",
            "A nivel general las actividades que bienestar brinda para los aprendices del centro."
        ]
    },
    {
        id: "seccion_6",
        titulo: "Satisfacción General",
        explicacion: "Por favor responda las siguientes preguntas de satisfacción general de su proceso formativo. *",
        preguntas: ["si", "no"]
    }
];

const CAMPOS_CARACTERIZACION = [
    'rango_edad',
    'estrato',
    'grupo_poblacional',
    'sede',
    'otra_sede',
    'jornada',
    'nivel_formacion'
];

let seccionActual = 0;
let respuestasEncuesta = JSON.parse(sessionStorage.getItem('respuestas_encuesta') || '{}');

function obtenerClaveLocalCaracterizacion(cedula) {
    const ced = (cedula || sessionStorage.getItem('cedula_busqueda') || '').trim();
    return ced ? `sena_caracterizacion_${ced}` : null;
}

function guardarCaracterizacionEnAlmacenamiento(cedula) {
    const clave = obtenerClaveLocalCaracterizacion(cedula);
    const datos = {};

    CAMPOS_CARACTERIZACION.forEach((id) => {
        const el = document.getElementById(id);
        const val = el ? String(el.value || '').trim() : '';
        datos[id] = val;
        sessionStorage.setItem(id, val);
    });

    if (clave) {
        const tieneDatos = Object.values(datos).some((v) => v !== '');
        if (tieneDatos) {
            localStorage.setItem(clave, JSON.stringify(datos));
        } else {
            localStorage.removeItem(clave);
        }
    }
}

function aplicarValoresCaracterizacion(origenDatos, cedula) {
    const datos = origenDatos && typeof origenDatos === 'object' ? origenDatos : {};

    CAMPOS_CARACTERIZACION.forEach((id) => {
        const el = document.getElementById(id);
        if (!el) return;

        if (id === 'sede') {
            const sedeRaw = datos.sede !== undefined && datos.sede !== null ? String(datos.sede).trim() : '';
            const opciones = Array.from(el.options).map((o) => o.value);

            if (!sedeRaw) {
                el.value = '';
                sessionStorage.setItem('sede', '');
                if (typeof verificarSede === 'function') verificarSede('');
            } else if (opciones.includes(sedeRaw)) {
                el.value = sedeRaw;
                sessionStorage.setItem('sede', sedeRaw);
                if (typeof verificarSede === 'function') verificarSede(sedeRaw);
                if (sedeRaw === 'OTRA' && datos.otra_sede) {
                    const otraEl = document.getElementById('otra_sede');
                    if (otraEl) {
                        otraEl.value = String(datos.otra_sede).trim();
                        sessionStorage.setItem('otra_sede', otraEl.value);
                    }
                }
            } else {
                el.value = 'OTRA';
                sessionStorage.setItem('sede', 'OTRA');
                if (typeof verificarSede === 'function') verificarSede('OTRA');
                const otraEl = document.getElementById('otra_sede');
                if (otraEl) {
                    const textoSede = datos.otra_sede ? String(datos.otra_sede).trim() : sedeRaw;
                    otraEl.value = textoSede;
                    sessionStorage.setItem('otra_sede', textoSede);
                }
            }
            return;
        }

        if (id === 'otra_sede') {
            const valOtra = datos.otra_sede !== undefined && datos.otra_sede !== null ? String(datos.otra_sede).trim() : '';
            if (valOtra && !el.value) {
                el.value = valOtra;
                sessionStorage.setItem('otra_sede', valOtra);
            }
            return;
        }

        const val = datos[id] !== undefined && datos[id] !== null ? String(datos[id]).trim() : '';
        const existeOpcion = Array.from(el.options).some((opt) => opt.value === val);
        el.value = existeOpcion ? val : '';
        sessionStorage.setItem(id, el.value);
    });

    guardarCaracterizacionEnAlmacenamiento(cedula);

    if (typeof actualizarProgresoCaracterizacion === 'function') {
        actualizarProgresoCaracterizacion();
    }
}

document.addEventListener('DOMContentLoaded', () => {
    CAMPOS_CARACTERIZACION.forEach((id) => {
        const el = document.getElementById(id);
        if (el) {
            el.value = sessionStorage.getItem(id) || '';
            el.addEventListener('change', () => {
                guardarCaracterizacionEnAlmacenamiento();
                if (typeof actualizarProgresoCaracterizacion === 'function') {
                    actualizarProgresoCaracterizacion();
                }
                verificarEstadoEvaluacion();
                actualizarAsistenteIA();
            });
            el.addEventListener('input', () => {
                guardarCaracterizacionEnAlmacenamiento();
                if (typeof actualizarProgresoCaracterizacion === 'function') {
                    actualizarProgresoCaracterizacion();
                }
                actualizarAsistenteIA();
            });
        }
    });

    const cedulaPrevia = sessionStorage.getItem('cedula_busqueda');
    if (cedulaPrevia) {
        realizarBusquedaAutomatica(cedulaPrevia);
    } else {
        mostrarNotificacion("⚠️ No se encontró una sesión activa con cédula.", "error");
    }

    document.addEventListener('click', async (e) => {
        if (e.target && e.target.id === 'btn_siguiente_encuesta') {
            await manejarSiguienteSeccion();
        }
        
        if (e.target && e.target.id === 'btn_finalizar_evaluacion') {
            e.preventDefault();
            const confirmado = await confirmarEnvioEvaluacion();
            if (confirmado) {
                if (typeof enviarFormularioEvaluacion === 'function') {
                    enviarFormularioEvaluacion();
                } else if (e.target.form) {
                    e.target.form.submit();
                }
            }
        }
    });

    window.addEventListener('focus', () => {
        if (sessionStorage.getItem('cedula_busqueda')) {
            verificarEstadoEvaluacion();
        }
    });

    document.addEventListener('visibilitychange', () => {
        if (!document.hidden && sessionStorage.getItem('cedula_busqueda')) {
            verificarEstadoEvaluacion();
        }
    });

    if (typeof actualizarProgresoCaracterizacion === 'function') {
        actualizarProgresoCaracterizacion();
    }
    actualizarAsistenteIA();
});

function mostrarNotificacion(mensaje, tipo = 'success') {
    const alertaAntigua = document.getElementById('notificacion_flotante');
    if (alertaAntigua) alertaAntigua.remove();

    const notificacion = document.createElement('div');
    notificacion.id = 'notificacion_flotante';
    notificacion.innerText = mensaje;
    
    notificacion.style.position = 'fixed';
    notificacion.style.top = '20px';
    notificacion.style.right = '20px';
    notificacion.style.padding = '15px 25px';
    notificacion.style.backgroundColor = tipo === 'success' ? '#009e47' : '#d9534f';
    notificacion.style.color = 'white';
    notificacion.style.fontWeight = 'bold';
    notificacion.style.borderRadius = '8px';
    notificacion.style.boxShadow = '0 4px 12px rgba(0,0,0,0.15)';
    notificacion.style.zIndex = '9999';
    notificacion.style.transition = 'opacity 0.5s ease';

    document.body.appendChild(notificacion);

    setTimeout(() => {
        notificacion.style.opacity = '0';
        setTimeout(() => notificacion.remove(), 500);
    }, 3000);
}

function confirmarEnvioEvaluacion() {
    return new Promise((resolve) => {
        const modalExistente = document.getElementById('modal_confirmacion_custom');
        if (modalExistente) modalExistente.remove();

        const overlay = document.createElement('div');
        overlay.id = 'modal_confirmacion_custom';
        overlay.style.position = 'fixed';
        overlay.style.top = '0';
        overlay.style.left = '0';
        overlay.style.width = '100%';
        overlay.style.height = '100%';
        overlay.style.backgroundColor = 'rgba(0, 0, 0, 0.5)';
        overlay.style.display = 'flex';
        overlay.style.justifyContent = 'center';
        overlay.style.alignItems = 'center';
        overlay.style.zIndex = '10000';

        const caja = document.createElement('div');
        caja.style.backgroundColor = 'white';
        caja.style.padding = '25px 30px';
        caja.style.borderRadius = '10px';
        caja.style.boxShadow = '0 5px 15px rgba(0,0,0,0.3)';
        caja.style.textAlign = 'center';
        caja.style.maxWidth = '400px';
        caja.style.width = '90%';

        caja.innerHTML = `
            <h3 style="margin-top: 0; color: #333; font-size: 18px;">Confirmar envío</h3>
            <p style="color: #555; font-size: 14px; margin-bottom: 20px;">¿Está seguro de enviar esta evaluación?</p>
            <div style="display: flex; justify-content: center; gap: 10px;">
                <button type="button" id="btn_cancelar_custom" style="padding: 8px 16px; background-color: #6c757d; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: bold;">Cancelar</button>
                <button type="button" id="btn_aceptar_custom" style="padding: 8px 16px; background-color: #009e47; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: bold;">Aceptar</button>
            </div>
        `;

        overlay.appendChild(caja);
        document.body.appendChild(overlay);

        document.getElementById('btn_aceptar_custom').onclick = () => {
            overlay.remove();
            resolve(true);
        };

        document.getElementById('btn_cancelar_custom').onclick = () => {
            overlay.remove();
            resolve(false);
        };
    });
}

function validarAccesoContingencia() {
    const claveIngresada = prompt("Ingrese la clave de administrador:");
    if (claveIngresada === "Admin123") {
        window.location.href = "/contingencia";
    } else if (claveIngresada !== null) {
        mostrarNotificacion("Clave incorrecta.", "error");
    }
}

async function realizarBusquedaAutomatica(cedula) {
    const spinner = document.getElementById('spinner');
    if (spinner) spinner.style.display = 'block';
    
    try {
        const response = await fetch(`/buscar_aprendiz?cedula=${encodeURIComponent(cedula)}`);
        const data = await response.json();
        
        if (data.encontrado) {
            const divCalidad = document.getElementById('calidad_formacion');
            if (divCalidad) divCalidad.style.display = 'block';
            
            const est = data.datos.estudiante;
            const nombre = est.NOMBRE_COMPLETO || est.NOMBRE || est.nombre || 'N/A';
            const ficha = est.FICHA || est.ficha || '-';
            const cedulaReal = est.CEDULA || est.cedula || cedula;

            sessionStorage.setItem('nombre_aprendiz', nombre);
            sessionStorage.setItem('ficha_aprendiz', ficha);
            
            const labels = { 
                'lbl_nombre': nombre, 
                'lbl_cedula': cedulaReal, 
                'lbl_ficha': ficha, 
                'lbl_programa': est.PROGRAMA || est.programa || '-' 
            };
            Object.entries(labels).forEach(([id, val]) => {
                const el = document.getElementById(id);
                if (el) el.innerText = val;
            });

            const datosEstudianteCar = {};
            CAMPOS_CARACTERIZACION.forEach((campo) => {
                const mayus = campo.toUpperCase();
                if (data.datos.caracterizacion && data.datos.caracterizacion[campo] !== undefined) {
                    datosEstudianteCar[campo] = data.datos.caracterizacion[campo];
                } else if (est[campo] !== undefined) {
                    datosEstudianteCar[campo] = est[campo];
                } else if (est[mayus] !== undefined) {
                    datosEstudianteCar[campo] = est[mayus];
                }
            });
            
            await cargarDatosPreviosAprendiz(cedulaReal, datosEstudianteCar);
            
            const tbody = document.getElementById('tabla_instructores');
            if (tbody) {
                tbody.innerHTML = '';
                const instructores = data.datos.instructores || [];
                
                instructores.forEach((inst, index) => {
                    const id = String(inst.ID || inst.id || index).trim();
                    const nombreInst = String(inst.NOMBRE || inst.nombre || '').trim();

                    const tr = document.createElement('tr');
                    tr.innerHTML = `<td>${index + 1}</td><td>${nombreInst}</td><td>${inst.ASIGNATURA || inst.asignatura}</td>
                                    <td><button type="button" class="btn-evaluar" data-id="${id}" data-nombre="${nombreInst.replace(/"/g, '&quot;')}">Evaluar</button></td>`;
                    tr.querySelector('.btn-evaluar').onclick = () => guardarContexto(nombreInst, id);
                    tbody.appendChild(tr);
                });
            }
            await verificarEstadoEvaluacion();
        } else {
            mostrarNotificacion("⚠️ Cédula no encontrada en el sistema.", "error");
            limpiarInterfazAprendiz();
        }
    } catch (e) { 
        mostrarNotificacion("Error de conexión con el servidor.", "error"); 
    } finally { 
        if (spinner) spinner.style.display = 'none'; 
    }
}

async function cargarDatosPreviosAprendiz(cedula, respaldoCaracterizacion = {}) {
    let datosCombinados = { ...respaldoCaracterizacion };

    const claveLocal = obtenerClaveLocalCaracterizacion(cedula);
    if (claveLocal) {
        const rawLocal = localStorage.getItem(claveLocal);
        if (rawLocal) {
            try {
                const parsedLocal = JSON.parse(rawLocal);
                datosCombinados = { ...datosCombinados, ...parsedLocal };
            } catch (_) {}
        }
    }

    try {
        const res = await fetch(`/obtener_datos_previos?cedula=${encodeURIComponent(cedula)}`);
        const resultado = await res.json();

        if (resultado.encontrado && resultado.datos && typeof resultado.datos === 'object') {
            const d = resultado.datos;
            CAMPOS_CARACTERIZACION.forEach((id) => {
                if (d[id] !== undefined && d[id] !== null && String(d[id]).trim() !== '') {
                    datosCombinados[id] = String(d[id]).trim();
                }
            });

            Object.keys(d).forEach((key) => {
                if (key.startsWith('p_') || key.startsWith('p17_') || key.startsWith('p18_') || key.startsWith('p19_')) {
                    respuestasEncuesta[key] = d[key];
                }
            });
            sessionStorage.setItem('respuestas_encuesta', JSON.stringify(respuestasEncuesta));
            if (Object.keys(respuestasEncuesta).length > 0) {
                sessionStorage.setItem('encuesta_calidad_completada', 'true');
            }
        }

        aplicarValoresCaracterizacion(datosCombinados, cedula);
        inicializarEncuesta();
        verificarEstadoEvaluacion();
        actualizarAsistenteIA();
    } catch (e) { 
        aplicarValoresCaracterizacion(datosCombinados, cedula);
        inicializarEncuesta(); 
        verificarEstadoEvaluacion();
        actualizarAsistenteIA();
    }
}

function limpiarInterfazAprendiz() {
    const ids = ['calidad_formacion', 'lbl_nombre', 'lbl_cedula', 'lbl_ficha', 'lbl_programa', 'tabla_instructores'];
    ids.forEach((id) => {
        const el = document.getElementById(id);
        if (el) {
            if (id === 'calidad_formacion') el.style.display = 'none';
            else if (id === 'tabla_instructores') el.innerHTML = '';
            else el.innerText = "-";
        }
    });

    CAMPOS_CARACTERIZACION.forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.value = '';
        sessionStorage.removeItem(id);
    });

    if (typeof verificarSede === 'function') verificarSede('');
    if (typeof actualizarProgresoCaracterizacion === 'function') actualizarProgresoCaracterizacion();
}

async function verificarEstadoEvaluacion() {
    const cedula = sessionStorage.getItem('cedula_busqueda');
    if (!cedula) return;
    try {
        const resEval = await fetch(`/obtener_evaluaciones_aprendiz?cedula=${encodeURIComponent(cedula)}`);
        const evaluados = await resEval.json();
        const campos = ['rango_edad', 'estrato', 'grupo_poblacional', 'sede', 'jornada', 'nivel_formacion'];
        const encuestaTerminada = sessionStorage.getItem('encuesta_calidad_completada') === 'true';
        
        let camposLlenos = campos.every((id) => {
            const el = document.getElementById(id);
            if (!el) return true;
            if (id === 'sede' && el.value === 'OTRA' && document.getElementById('otra_sede')?.value.trim() === "") return false;
            return el.value && el.value !== "Seleccione...";
        });
        
        const botonesEvaluar = document.querySelectorAll('.btn-evaluar');
        let totalInstructores = botonesEvaluar.length;
        let evaluadosCount = 0;
        
        botonesEvaluar.forEach((btn) => {
            const idBoton = String(btn.getAttribute('data-id')).trim();
            const nombreBoton = btn.getAttribute('data-nombre') || btn.closest('tr')?.children[1]?.textContent?.trim() || '';
            const estaEvaluado = evaluados.includes(idBoton) || (nombreBoton && evaluados.includes(nombreBoton));

            if (estaEvaluado) evaluadosCount++;
            btn.disabled = estaEvaluado || !(camposLlenos && encuestaTerminada);
            btn.innerText = estaEvaluado ? "Evaluado" : "Evaluar";
            btn.style.backgroundColor = estaEvaluado ? "#6c757d" : (camposLlenos && encuestaTerminada ? "#009e47" : "#ccc");
            btn.style.color = "#ffffff";
            btn.style.cursor = btn.disabled ? "not-allowed" : "pointer";
            btn.title = "";
        });

        if (totalInstructores > 0 && evaluadosCount >= totalInstructores) {
            mostrarEncuestaFinalizada();
        }

        actualizarAsistenteIA(totalInstructores, evaluadosCount);

    } catch (e) { 
        console.error(e); 
    }
}

function mostrarEncuestaFinalizada() {
    const colIzquierda = document.querySelector('.col-izquierda');
    const colDerecha = document.querySelector('.col-derecha');
    const contenedorPrincipal = colDerecha?.parentElement;
    
    if (colIzquierda) colIzquierda.style.display = 'none';
    
    if (contenedorPrincipal) {
        contenedorPrincipal.style.display = 'flex';
        contenedorPrincipal.style.justifyContent = 'center';
        contenedorPrincipal.style.alignItems = 'center';
        contenedorPrincipal.style.width = '100%';
    }

    if (colDerecha) {
        colDerecha.style.width = '100%';
        colDerecha.style.maxWidth = '100%';
        colDerecha.style.display = 'flex';
        colDerecha.style.justifyContent = 'center';
        colDerecha.style.alignItems = 'center';
        
        colDerecha.querySelectorAll('.card, .card-busqueda').forEach((el) => {
            if (el.id !== 'pantalla_final') el.style.display = 'none';
        });
    }
    
    const pantallaFinal = document.getElementById('pantalla_final');
    if (pantallaFinal) {
        pantallaFinal.style.display = 'block';
        pantallaFinal.style.width = '100%';
        pantallaFinal.style.maxWidth = '450px';
        pantallaFinal.style.margin = '40px auto';
        pantallaFinal.style.textAlign = 'center';
    }
}

function inicializarEncuesta() {
    const control = document.getElementById('control_encuesta');
    const contenedor = document.getElementById('preguntas_calidad');
    if (sessionStorage.getItem('encuesta_calidad_completada') === 'true') {
        if (control) control.style.display = 'none';
        if (contenedor) contenedor.innerHTML = `<p style="color: green; font-weight:bold;">✔ Encuesta de Calidad completada.</p>`;
    } else {
        if (control) control.style.display = 'block';
        seccionActual = 0;
        renderizarSeccion();
    }
    actualizarAsistenteIA();
}

function renderizarSeccion() {
    const contenedor = document.getElementById('preguntas_calidad');
    if (!contenedor) return;
    const seccion = seccionesEncuesta[seccionActual];
    let html = `<h4>${seccion.titulo}</h4><p>${seccion.explicacion}</p>`;
    
    if (seccion.id === "seccion_6") {
        const v17 = respuestasEncuesta['p17_satisfaccion'] || '';
        html += `<p style="font-weight: 600; color: #1e293b; margin-top: 10px;">17. ¿Está satisfecho con su experiencia general? *</p>
                 <div style="display: flex; gap: 15px; margin-top: 5px; margin-bottom: 15px;">
                     <label><input type="radio" name="p17_satisfaccion" value="si" ${v17 == 'si' ? 'checked' : ''} onchange="toggleJustificacion(this.value)"> Sí</label>
                     <label><input type="radio" name="p17_satisfaccion" value="no" ${v17 == 'no' ? 'checked' : ''} onchange="toggleJustificacion(this.value)"> No</label>
                 </div>
                 <div id="contenedor_justificacion" style="display: ${v17 == 'no' ? 'block' : 'none'}; margin-bottom: 15px;">
                    <p style="font-weight: 600; color: #1e293b;">18. ¿Por qué no? *</p>
                    <input type="text" id="p18_justificacion" value="${respuestasEncuesta['p18_justificacion'] || ''}" placeholder="Escriba su justificación..." style="width:100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px; margin-top: 5px;">
                 </div>
                 <p style="font-weight: 600; color: #1e293b; margin-top: 10px;">19. ¿Satisfecho con su proceso de formación? *</p>
                 <div style="display: flex; gap: 15px; margin-top: 5px;">
                     <label><input type="radio" name="p19_proceso" value="si" ${respuestasEncuesta['p19_proceso'] == 'si' ? 'checked' : ''}> Sí</label>
                     <label><input type="radio" name="p19_proceso" value="no" ${respuestasEncuesta['p19_proceso'] == 'no' ? 'checked' : ''}> No</label>
                 </div>`;
    } else {
        html += `<div style="width: 100%; overflow-x: auto;"><table style="width: 100%; min-width: 520px; border-collapse: collapse; margin-top: 10px;"><thead><tr style="background: #f1f5f9;"><th style="padding: 10px; text-align: left; min-width: 240px;">Pregunta</th><th style="padding: 10px 8px; text-align: center; min-width: 52px;">1</th><th style="padding: 10px 8px; text-align: center; min-width: 52px;">2</th><th style="padding: 10px 8px; text-align: center; min-width: 52px;">3</th><th style="padding: 10px 8px; text-align: center; min-width: 52px;">4</th></tr></thead><tbody>`;
        seccion.preguntas.forEach((p, idx) => {
            const name = `p_${seccionActual}_${idx}`;
            const sel = respuestasEncuesta[name] || '';
            html += `<tr style="border-bottom: 1px solid #e2e8f0;"><td style="padding: 10px; text-align: left; word-break: break-word;">${idx + 1}. ${p}</td>${[1,2,3,4].map(v => `<td style="padding: 10px 8px; text-align: center; min-width: 52px;"><input type="radio" name="${name}" value="${v}" ${sel == v ? 'checked' : ''} required></td>`).join('')}</tr>`;
        });
        html += `</tbody></table></div>`;
    }
    contenedor.innerHTML = html;
    const btn = document.getElementById('btn_siguiente_encuesta');
    if (btn) btn.innerText = (seccionActual === seccionesEncuesta.length - 1) ? "Finalizar Encuesta" : "Siguiente";
}

async function manejarSiguienteSeccion() {
    const seccion = seccionesEncuesta[seccionActual];
    if (seccion.id !== "seccion_6") {
        const inputs = document.querySelectorAll('#preguntas_calidad input[type="radio"]:checked');
        if (inputs.length < seccion.preguntas.length) return mostrarNotificacion("Responda todas las preguntas.", "error");
        inputs.forEach(i => respuestasEncuesta[i.name] = i.value);
    } else {
        const r17 = document.querySelector('input[name="p17_satisfaccion"]:checked');
        const r19 = document.querySelector('input[name="p19_proceso"]:checked');
        const just = document.getElementById('p18_justificacion');
        if (!r17 || !r19 || (r17.value === 'no' && (!just || !just.value.trim()))) return mostrarNotificacion("Responda todas las preguntas.", "error");
        respuestasEncuesta.p17_satisfaccion = r17.value;
        respuestasEncuesta.p19_proceso = r19.value;
        respuestasEncuesta.p18_justificacion = r17.value === 'no' ? just.value : '';
    }
    
    sessionStorage.setItem('respuestas_encuesta', JSON.stringify(respuestasEncuesta));

    if (seccionActual < seccionesEncuesta.length - 1) { 
        seccionActual++; 
        renderizarSeccion(); 
    } else { 
        const cedulaActual = sessionStorage.getItem('cedula_busqueda');
        guardarCaracterizacionEnAlmacenamiento(cedulaActual);

        const payload = {
            cedula: cedulaActual,
            caracterizacion: Object.fromEntries(CAMPOS_CARACTERIZACION.map(id => [id, document.getElementById(id)?.value || ''])),
            respuestas_encuesta: respuestasEncuesta
        };
        try {
            const res = await fetch('/guardar_encuesta_calidad', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) });
            const data = await res.json();
            if (data.success) {
                sessionStorage.setItem('encuesta_calidad_completada', 'true');
                inicializarEncuesta(); 
                verificarEstadoEvaluacion(); 
                mostrarNotificacion("¡Guardado exitoso!", "success");
            } else {
                mostrarNotificacion("Error: " + data.message, "error");
            }
        } catch (e) { 
            mostrarNotificacion("Error de conexión.", "error"); 
        }
    }
    actualizarAsistenteIA();
}

function toggleJustificacion(v) { 
    const contenedorJustificacion = document.getElementById('contenedor_justificacion');
    if (contenedorJustificacion) {
        contenedorJustificacion.style.display = (v === 'no') ? 'block' : 'none'; 
    }
}

function guardarContexto(nombre, id) {
    guardarCaracterizacionEnAlmacenamiento();
    sessionStorage.setItem('instructor_seleccionado', nombre);
    window.location.href = `/evaluar?instructor_id=${id}`;
}

/* Lógica en tiempo real del Asistente IA del SENA */
function actualizarAsistenteIA(totalInstructores = 0, evaluadosCount = 0) {
    const mensajeBox = document.getElementById('asistente_mensaje');
    if (!mensajeBox) return;

    const campos = ['rango_edad', 'estrato', 'grupo_poblacional', 'sede', 'jornada', 'nivel_formacion'];
    let camposCompletos = campos.every((id) => {
        const el = document.getElementById(id);
        return el && el.value && el.value !== "Seleccione..." && el.value.trim() !== "";
    });

    const sedeVal = document.getElementById('sede')?.value;
    if (sedeVal === 'OTRA') {
        const otraSedeVal = document.getElementById('otra_sede')?.value.trim();
        if (!otraSedeVal) camposCompletos = false;
    }

    const encuestaTerminada = sessionStorage.getItem('encuesta_calidad_completada') === 'true';
    const botonesEvaluar = Array.from(document.querySelectorAll('.btn-evaluar'));
    const totalInst = totalInstructores > 0 ? totalInstructores : botonesEvaluar.length;
    
    let evaluadosInst = evaluadosCount;
    if (evaluadosCount === 0 && botonesEvaluar.length > 0) {
        botonesEvaluar.forEach((b) => {
            if (b.innerText === "Evaluado") evaluadosInst++;
        });
    }

    let mensaje = "";

    if (!camposCompletos) {
        mensaje = "📌 <strong>Paso 1:</strong> Por favor completa todos los campos del panel de <strong>caracterización</strong> a la izquierda para habilitar las evaluaciones.";
    } else if (!encuestaTerminada) {
        mensaje = "📝 <strong>Paso 2:</strong> ¡Muy bien con la caracterización! Ahora responde la <strong>Encuesta de Satisfacción</strong> a la derecha para avanzar.";
    } else if (totalInst > 0 && evaluadosInst < totalInst) {
        const pendientes = totalInst - evaluadosInst;
        mensaje = `🎯 <strong>Paso 3:</strong> ¡Excelente! Tienes habilitadas las evaluaciones. Te quedan <strong>${pendientes} de ${totalInst}</strong> instructor(es) por evaluar.`;
    } else {
        mensaje = "🎉 ¡Felicitaciones! Has completado satisfactoriamente tus datos y evaluaciones. ¡Buen trabajo!";
    }

    mensajeBox.innerHTML = mensaje;
}