document.addEventListener('keydown', function(e) {
    const items = document.querySelectorAll('.selectable');
    let currentIndex = Array.from(items).indexOf(document.activeElement);

    // Se nada estiver focado, foca no primeiro item ao apertar qualquer tecla
    if (currentIndex === -1) {
        items[0].focus();
        return;
    }

    switch(e.key) {
        case 'ArrowRight':
            if (currentIndex < items.length - 1) items[currentIndex + 1].focus();
            break;
        case 'ArrowLeft':
            if (currentIndex > 0) items[currentIndex - 1].focus();
            break;
        case 'ArrowDown':
            // Lógica simples: pula para o item que estiver visualmente abaixo (ou próximo container)
            // Por enquanto, apenas avança para facilitar o teste
            if (currentIndex + 3 < items.length) items[currentIndex + 3].focus();
            break;
        case 'ArrowUp':
            if (currentIndex - 3 >= 0) items[currentIndex - 3].focus();
            break;
        case 'Enter':
            // O Enter nativamente já "clica" no link focado
            break;
    }
});

function csrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
}

const volRange = document.getElementById('vol-range');
if (volRange) {
    fetch('/api/volume')
        .then(response => response.json())
        .then(data => {
            volRange.value = data.level;
        })
        .catch(() => {});

    volRange.addEventListener('input', function() {
        const level = this.value;
        fetch('/api/volume', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-Token': csrfToken()
            },
            body: JSON.stringify({level: level})
        });

        const icon = document.getElementById('vol-icon');
        if (!icon) return;
        if (level == 0) icon.className = "fas fa-volume-mute";
        else if (level < 50) icon.className = "fas fa-volume-low";
        else icon.className = "fas fa-volume-high";
    });
}
