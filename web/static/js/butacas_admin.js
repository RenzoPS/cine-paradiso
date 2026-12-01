const modalEdicion = document.getElementById('modal-edicion-butaca');
const formEdicion = document.getElementById('form-edicion-butaca');

function abrirModalEdicion(boton) {
    if (!modalEdicion || !formEdicion) {
        return;
    }

    formEdicion.action = boton.dataset.url;
    document.getElementById('edit-fila').value = boton.dataset.fila;
    document.getElementById('edit-numero').value = boton.dataset.numero;
    document.getElementById('edit-activo').checked = boton.dataset.activo === 'true';
    modalEdicion.classList.add('abierto');
}

function cerrarModalEdicion() {
    if (modalEdicion) {
        modalEdicion.classList.remove('abierto');
    }
}

document.querySelectorAll('[data-abrir-modal-butaca]').forEach((boton) => {
    boton.addEventListener('click', () => abrirModalEdicion(boton));
});

document.querySelectorAll('[data-cerrar-modal-butaca]').forEach((boton) => {
    boton.addEventListener('click', cerrarModalEdicion);
});

const selectorSala = document.getElementById('selector-sala');

if (selectorSala) {
    selectorSala.addEventListener('change', () => selectorSala.form.submit());
}

const formGrilla = document.getElementById('form-grilla');

if (formGrilla) {
    formGrilla.addEventListener('submit', (evento) => {
        const mensaje = 'Esto actualizará la grilla de la sala y puede cancelar compras en asientos que queden fuera de rango. ¿Continuar?';

        if (!confirm(mensaje)) {
            evento.preventDefault();
        }
    });
}

document.querySelectorAll('.form-baja-butaca').forEach((form) => {
    form.addEventListener('submit', (evento) => {
        if (!confirm('¿Confirmás dar de baja esta butaca?')) {
            evento.preventDefault();
        }
    });
});