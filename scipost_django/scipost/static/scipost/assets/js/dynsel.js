function setDynselValue(control, value, label) {
    const select = control.querySelector('select');
    if (!select) return;

    select.replaceChildren();

    if (value !== null) {
        const option = document.createElement('option');
        option.value = value;
        option.textContent = label;
        option.selected = true;
        select.appendChild(option);
    }

    select.dispatchEvent(new Event('change', { bubbles: true }));
}

document.addEventListener('click', event => {
    if (!(event.target instanceof Element)) return;

    const result = event.target.closest('[data-dynsel-option]');
    if (result) {
        const control = result.closest('.hx-dynsel');
        if (control && result.dataset.value !== undefined) {
            setDynselValue(control, result.dataset.value, result.textContent);
        }
        return;
    }

    const clear = event.target.closest('[data-dynsel-clear]');
    if (clear) {
        const control = clear.closest('.hx-dynsel');
        if (control) {
            setDynselValue(control, null, '');
        }
    }
});
