function queueStatus(row, active) {
    switch (row.state) {
        case 'DRAFT': return 'Formularz w Chrome · oczekuje na potwierdzenie GCK'
        case 'OPENING': return 'Przygotowywanie szkicu w Chrome'
        case 'ERROR': return 'Błąd przygotowania'+(row.failureStage ? ' · '+row.failureStage : '')+' · otwórz sprawę, aby ponowić'
        case 'DONE': return 'Zakończone · zgłoszone do GCK, zdjęcia przeniesione i ukryte w Apple Photos'
        case 'PHOTOS': return 'Wysłano do GCK · zdjęcia czekają na przeniesienie i ukrycie w Apple Photos'
        case 'REVIEW': return 'Do weryfikacji'
        case 'READY': {
            const reasons = []
            if (active) reasons.push('czeka na sprawę #'+active.id)
            if (row.blockedUntil) reasons.push('limit GCK do '+row.blockedUntil)
            if (!reasons.length) reasons.push(row.position === 1 ? 'czeka na kolejny cykl' : 'czeka na wcześniejsze sprawy')
            return 'Gotowe · '+reasons.join(' · ')
        }
        default: return 'Nieznany status'
    }
}

function startQueue() {
    const queue = document.querySelector('#queue')
    const refresh = document.querySelector('#refresh')
    const updated = document.querySelector('#updated')
    let previous
    function render(rows) {
        const active = rows.find(row=>['DRAFT','OPENING'].includes(row.state))
        const cards = rows.map(row=>{
            const card = document.createElement('a')
            card.id = 'sprawa-'+row.id
            card.href = '/#'+card.id
            card.dataset.state = row.state
            card.dataset.brand = brandKind(row)
            card.dataset.tempHidden = row.hiddenReason ? 'yes' : 'no'
            const position = document.createElement('strong')
            position.textContent = row.position ? 'Pozycja '+row.position : 'Sprawa #'+row.id
            const car = document.createElement('div')
            const title = document.createElement('b')
            title.textContent = [row.brand,formatPlate(row.plate)].filter(Boolean).join(' ') || 'Pojazd do uzupełnienia'
            const details = document.createElement('small')
            const address = row.street ? row.street+' '+row.customBuilding : row.bay ? 'Zatoka '+row.bay : ''
            details.textContent = [row.position ? '#'+row.id : '',row.taken,address].filter(Boolean).join(' · ')
            car.append(title,details)
            if (row.hiddenReason) {
                const note = document.createElement('small')
                note.textContent = 'Ukryte tymczasowo: '+row.hiddenReason
                car.append(note)
            }
            const status = document.createElement('span')
            status.textContent = queueStatus(row,active)
            card.append(position,car,status)
            return card
        })
        queue.replaceChildren(...cards)
        renderOverview(rows)
        if (!rows.length) queue.textContent = 'Brak aktywnych spraw.'
        if (!previous) document.getElementById(location.hash.slice(1))?.scrollIntoView()
    }
    async function load() {
        if (refresh.disabled) return
        refresh.disabled = true
        try {
            const response = await fetch('/queue/status')
            if (!response.ok) throw Error()
            const rows = await response.json()
            const snapshot = JSON.stringify(rows)
            if (snapshot !== previous) render(rows)
            previous = snapshot
            updated.textContent = 'Gotowe: '+rows.filter(r=>r.state==='READY').length+' · Do weryfikacji: '+
                rows.filter(r=>r.state==='REVIEW' && !r.hiddenReason).length+' · Aktualizacja '+new Date().toLocaleTimeString('pl-PL')
        } catch {
            updated.textContent = 'Nie udało się odświeżyć kolejki. Dane mogą być nieaktualne.'
        } finally { refresh.disabled = false }
    }
    refresh.onclick = load
    document.addEventListener('visibilitychange',()=>{ if (!document.hidden) load() })
    setInterval(()=>{ if (!document.hidden) load() },30000)
    load()
}
if (typeof document !== 'undefined') startQueue()
