// Shows the build (version+commit) in the lower left corner. Failure leaves the page without a badge.
if (typeof document !== 'undefined') {
    fetch('/version').then(response => response.ok ? response.json() : Promise.reject()).then(info => {
        const badge = document.createElement('div')
        badge.className = 'version-badge'
        badge.textContent = 'v' + info.display
        badge.title = info.built ? 'Zbudowano ' + info.built : 'Wersja aplikacji'
        document.body.append(badge)
    }).catch(() => {})
}
