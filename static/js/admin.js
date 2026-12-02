/**
 * admin.js - Lógica del panel de administración sin estados de instructores/aprendices
 */

function normalizarTextoInstructor(str) {
    if (!str) return '';
    return String(str)
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/\s+/g, " ")
        .trim();
}

function normalizarFichaValor(ficha) {
    const limpio = String(ficha || '').replace(/\.0$/, '').trim();
    return limpio || 'Sin ficha';
}

function escaparHtml(texto) {
    return String(texto ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function escaparJsComillaSimple(texto) {
    return String(texto ?? '')
        .replace(/\\/g, '\\\\')
        .replace(/'/g, "\\'");
}

document.addEventListener('DOMContentLoaded', function () {
    const temaGuardado = localStorage.getItem('sena_admin_tema') || 'light';
    document.body.classList.toggle('tema-oscuro-admin', temaGuardado === 'dark');
    verificarSesionActiva();
});

function esModoOscuroAdmin() {
    return document.body.classList.contains('tema-oscuro-admin');
}

async function verificarSesionActiva() {
    try {
        const res = await fetch('/ver_resultados');
        if (res.ok) {
            const overlay = document.getElementById('login-overlay');
            if (overlay) overlay.style.display = 'none';
            cargarTodosLosResultados();
        }
    } catch (err) {
        console.log("Sesión no iniciada.");
    }
}

async function validarClaveFormulario(clave) {
    if (!clave) return alert("Por favor ingrese la clave.");
    try {
        const res = await fetch('/validar_admin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ clave: clave })
        });
        const data = await res.json();
        if (data.autorizado) {
            const overlay = document.getElementById('login-overlay');
            if (overlay) overlay.style.display = 'none';
            cargarTodosLosResultados();
        } else {
            alert("Acceso denegado.");
        }
    } catch (err) {
        alert("Error de conexión.");
    }
}

async function buscarAprendiz() {
    const input = document.getElementById('busqueda_cedula');
    if (!input) return;
    const cedula = input.value.trim();
    if (!cedula) return alert("Ingrese una cédula");

    try {
        const [resB, resR] = await Promise.all([
            fetch(`/buscar_aprendiz_admin?cedula=${encodeURIComponent(cedula)}`),
            fetch('/ver_resultados')
        ]);

        if (resB.status === 403 || resR.status === 403) {
            window.location.reload();
            return;
        }

        if (!resB.ok || !resR.ok) {
            throw new Error("Respuesta inválida del servidor");
        }

        const dataAprendiz = await resB.json();
        const todosLosRegistros = await resR.json();

        const contenedor = document.getElementById('resultado_busqueda');
        if (!contenedor) return;

        if (dataAprendiz.encontrado && dataAprendiz.datos) {
            const evaluaciones = Array.isArray(todosLosRegistros) ? todosLosRegistros : [];

            const evaluacionesDelAprendiz = evaluaciones.filter(r => {
                const rCed = String(r.cedula_aprendiz || r.cedula || r.cedula_estudiante || '').trim();
                return rCed === cedula;
            });

            const estObj = dataAprendiz.datos.estudiante || {};
            const nombreEstudiante = estObj.NOMBRE || estObj.nombre || "Aprendiz";
            const fichaRawAprendiz = String(estObj.FICHA || estObj.ficha || '').replace(/\.0$/, '').trim();
            const fichaAprendiz = fichaRawAprendiz ? normalizarFichaValor(fichaRawAprendiz) : '';

            const oscuro = esModoOscuroAdmin();
            const cardBg = oscuro ? '#162032' : '#fdfdfe';
            const cardBorder = oscuro ? '#26354d' : '#e3e6f0';
            const titleColor = oscuro ? '#f8fafc' : '#2c3e50';
            const subtitleColor = oscuro ? '#94a3b8' : '#6c757d';
            const nombreInstColor = oscuro ? '#f1f5f9' : '#333333';
            const asigColor = oscuro ? '#cbd5e1' : '#555555';

            const instructoresLista = Array.isArray(dataAprendiz.datos.instructores)
                ? dataAprendiz.datos.instructores
                : [];

            let html = `
                <div style="background: ${cardBg}; border: 1px solid ${cardBorder}; border-radius: 10px; padding: 14px;">
                    <div style="border-bottom: 2px solid #107040; padding-bottom: 8px; margin-bottom: 10px;">
                        <h4 style="margin: 0; color: ${titleColor}; font-size: 0.98rem;">
                            <i class="fa-solid fa-user-graduate"></i> ${escaparHtml(nombreEstudiante)}
                        </h4>
                        <small style="color: ${subtitleColor};">Cédula: ${escaparHtml(cedula)}${fichaAprendiz ? ` • Ficha: ${escaparHtml(fichaAprendiz)}` : ''}</small>
                    </div>
                    <p style="color: ${subtitleColor}; font-weight: 600; font-size: 0.85rem; margin: 0 0 10px 0;">
                        Evaluaciones por Instructor (${instructoresLista.length}):
                    </p>
                    <div style="display: flex; flex-direction: column; gap: 8px;">`;

            if (!instructoresLista.length) {
                html += `<div style="padding: 10px; border-radius: 6px; font-size: 0.85rem; color: ${subtitleColor}; border: 1px dashed ${cardBorder};">No hay instructores asociados a la ficha de este aprendiz.</div>`;
            }

            instructoresLista.forEach(inst => {
                const idInst = String(inst.ID || inst.id || '').trim();
                const nombreCrudoInst = String(inst.NOMBRE || inst.nombre || '').trim();
                const asignatura = inst.asignatura || inst.ASIGNATURA || 'Sin asignatura';
                const instLimpio = normalizarTextoInstructor(nombreCrudoInst);

                const evaluado = Boolean(inst.completado) || evaluacionesDelAprendiz.some(r => {
                    const rId = String(r.instructor_id || '').trim();
                    const rNom = normalizarTextoInstructor(r.instructor_evaluado || r.instructor || r.nombre_instructor || '');
                    const coincideId = idInst && rId && idInst.toLowerCase() === rId.toLowerCase();
                    const coincideNom = rNom && instLimpio && (rNom === instLimpio || rNom.includes(instLimpio) || instLimpio.includes(rNom));
                    return coincideId || coincideNom;
                });

                const cedulaSegura = escaparJsComillaSimple(cedula);
                const nombreSeguro = escaparJsComillaSimple(nombreCrudoInst);

                const itemBg = evaluado
                    ? (oscuro ? 'rgba(22, 101, 52, 0.22)' : '#f4fcf7')
                    : (oscuro ? 'rgba(133, 100, 4, 0.18)' : '#fffdf5');

                const itemBorder = evaluado
                    ? (oscuro ? '#15803d' : '#d4edda')
                    : (oscuro ? '#a16207' : '#ffeeba');

                const badgeBg = evaluado
                    ? (oscuro ? '#14532d' : '#d4edda')
                    : (oscuro ? '#713f12' : '#fff3cd');

                const badgeColor = evaluado
                    ? (oscuro ? '#bbf7d0' : '#155724')
                    : (oscuro ? '#fef08a' : '#856404');

                const estadoTexto = evaluado ? 'Evaluado' : 'Pendiente';
                const iconoEstado = evaluado ? '✅' : '⏳';

                html += `
                    <div style="background: ${itemBg}; border: 1px solid ${itemBorder}; border-radius: 8px; padding: 10px 12px; display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;">
                        <div style="display: flex; align-items: flex-start; gap: 8px; min-width: 180px; flex: 1;">
                            <span style="font-size: 16px; line-height: 1.2;">${iconoEstado}</span>
                            <div style="min-width: 0;">
                                <div style="color: ${nombreInstColor}; font-size: 0.88rem; font-weight: 700; word-break: break-word;">${escaparHtml(nombreCrudoInst)}</div>
                                <small style="color: ${asigColor}; font-weight: 500; display: block; margin-top: 2px;">📚 ${escaparHtml(asignatura)}</small>
                            </div>
                        </div>
                        <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                            <span style="padding: 3px 9px; font-size: 0.75rem; border-radius: 999px; font-weight: 700; background-color: ${badgeBg}; color: ${badgeColor}; white-space: nowrap;">
                                ${estadoTexto}
                            </span>
                            ${evaluado ? `
                                <button type="button" onclick="habilitarReintentoEspecifico('${cedulaSegura}', '${nombreSeguro}')" style="background: #f0ad4e; color: #ffffff; border: none; padding: 5px 10px; border-radius: 6px; cursor: pointer; font-size: 0.75rem; font-weight: 700; display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;">
                                    <i class="fa-solid fa-rotate-right"></i> Reintento
                                </button>` : ''}
                        </div>
                    </div>`;
            });

            html += `</div></div>`;
            contenedor.innerHTML = html;

        } else {
            contenedor.innerHTML = `<div style="padding: 10px; color: #a94442; background: #f2dede; border-radius: 6px; font-size: 0.88rem;">Aprendiz no encontrado en la base de datos.</div>`;
        }
    } catch (e) {
        console.error("Error crítico:", e);
    }
}

async function cargarTodosLosResultados() {
    try {
        const res = await fetch('/ver_resultados');
        if (res.status === 403) {
            window.location.reload();
            return;
        }
        const data = await res.json();
        if (Array.isArray(data)) {
            renderizarResultadosAgrupados(data);
        } else if (data && !data.error && Array.isArray(data.resultados)) {
            renderizarResultadosAgrupados(data.resultados);
        }
    } catch (err) {
        console.error("Error al cargar resultados:", err);
    }
}

function formatearFechaRegistro(fechaRaw) {
    if (!fechaRaw) return '-';
    const str = String(fechaRaw).trim();
    const matchIso = str.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (matchIso) {
        return `${matchIso[3]}/${matchIso[2]}/${matchIso[1]}`;
    }
    const parsed = new Date(str);
    if (!Number.isNaN(parsed.getTime())) {
        const d = String(parsed.getDate()).padStart(2, '0');
        const m = String(parsed.getMonth() + 1).padStart(2, '0');
        const y = parsed.getFullYear();
        return `${d}/${m}/${y}`;
    }
    return str.substring(0, 10);
}

function renderizarResultadosAgrupados(resultados) {
    const contenedor = document.getElementById('cuerpo_tabla_reporte');
    if (!contenedor) return;
    contenedor.innerHTML = '';

    if (!resultados || resultados.length === 0) {
        contenedor.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px; color: #64748b;">No hay registros o encuestas guardadas aún.</td></tr>`;
        return;
    }

    resultados.forEach(item => {
        const cedula = String(item.cedula_aprendiz || item.cedula || '').trim();
        const nombreAprendiz = String(item.nombre_aprendiz || '').trim();
        const instructorTexto = String(item.instructor_evaluado || item.instructor || item.nombre_instructor || '').trim();
        const cedulaSegura = escaparJsComillaSimple(cedula);
        const instructorSeguro = escaparJsComillaSimple(instructorTexto);
        const fechaFormateada = formatearFechaRegistro(item.fecha);
        const registroId = Number(item.id);

        contenedor.innerHTML += `
            <tr class="fila-registro-pro">
                <td class="col-fecha-pro" style="white-space: nowrap;">${escaparHtml(fechaFormateada)}</td>
                <td class="col-cedula-pro" style="white-space: nowrap;">${escaparHtml(cedula)}</td>
                <td class="col-nombre-pro">${escaparHtml(nombreAprendiz)}</td>
                <td class="col-instructor-pro">${escaparHtml(instructorTexto)}</td>
                <td class="col-acciones-pro" style="white-space: nowrap;">
                    <div class="acciones-grupo-pro" style="display: inline-flex; gap: 6px; align-items: center;">
                        <button type="button"
                                onclick="habilitarReintentoEspecifico('${cedulaSegura}', '${instructorSeguro}')"
                                class="btn-accion-pro btn-reintento-pro"
                                title="Habilitar reintento para este instructor">
                            <i class="fa-solid fa-rotate-right"></i>
                            <span>Reintento</span>
                        </button>
                        <button type="button"
                                onclick="borrarRegistro(${registroId})"
                                class="btn-accion-pro btn-borrar-pro"
                                title="Eliminar registro permanentemente">
                            <i class="fa-regular fa-trash-can"></i>
                            <span>Borrar</span>
                        </button>
                    </div>
                </td>
            </tr>`;
    });
}

async function habilitarReintentoEspecifico(cedula, nombreInstructor) {
    const confirmado = typeof mostrarModalConfirmacionCustom === 'function'
        ? await mostrarModalConfirmacionCustom(`¿Habilitar nueva evaluación para el instructor: ${escaparHtml(nombreInstructor)}?`)
        : confirm(`¿Habilitar nueva evaluación para el instructor: ${nombreInstructor}?`);
    if (!confirmado) return;

    try {
        const res = await fetch('/habilitar_reintento', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ cedula: String(cedula), instructor_id: String(nombreInstructor) })
        });

        if (res.status === 403) { window.location.reload(); return; }

        const data = await res.json();
        if (data.status === "success") {
            alert("¡Reintento habilitado correctamente!");
            await cargarTodosLosResultados();
            if (typeof cargarEstadisticas === 'function') cargarEstadisticas();
            const inputBusqueda = document.getElementById('busqueda_cedula');
            if (inputBusqueda && inputBusqueda.value.trim()) buscarAprendiz();
        } else {
            alert("Error: " + (data.message || "No se pudo habilitar el reintento."));
        }
    } catch (err) {
        console.error("Error al habilitar reintento:", err);
    }
}

async function borrarRegistro(id) {
    const confirmado = typeof mostrarModalConfirmacionCustom === 'function'
        ? await mostrarModalConfirmacionCustom("¿Está seguro de eliminar este registro?")
        : confirm("¿Está seguro de eliminar este registro?");
    if (!confirmado) return;

    try {
        const res = await fetch('/borrar_registro', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id })
        });

        if (res.status === 403) { window.location.reload(); return; }

        const data = await res.json();
        if (data.status === "success") {
            await cargarTodosLosResultados();
            if (typeof cargarEstadisticas === 'function') cargarEstadisticas();
            const inputBusqueda = document.getElementById('busqueda_cedula');
            if (inputBusqueda && inputBusqueda.value.trim()) buscarAprendiz();
        }
    } catch (err) {
        console.error("Error al borrar registro:", err);
    }
}