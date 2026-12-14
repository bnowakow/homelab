const prepareNow = document.querySelector('#prepare-now')
const feedback = document.querySelector('#prepare-feedback')
let schedule
let posting = false

function remaining(epoch) {
    const seconds = Math.max(0, Math.ceil((epoch - Date.now()) / 1000))
    return [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60]
        .map(value=>String(value).padStart(2,'0')).join(':')
}

function updateCountdowns() {
    for (const [action, element] of [['cycle','next-cycle'],['archive','next-archive']]) {
        const deadline = schedule?.[action]
        document.getElementById(element).textContent = !schedule ? 'brak danych' :
            !deadline || deadline <= Date.now() ? 'w toku lub oczekuje na wykonanie' : remaining(deadline)
    }
    const eta = document.getElementById('ready-eta')
    eta.textContent = !schedule ? 'brak danych' : !schedule.readyCount ? 'brak spraw gotowych' :
        relativeDuration(Math.max(0, schedule.readyDone - Date.now())) + ' (' + schedule.readyCount + ' ' +
        polishPlural(schedule.readyCount,'sprawa','sprawy','spraw') + ', z limitem odstępu)'
    // A due case starts within a minute. Only the interval limit counts down; an open draft or an
    // empty queue is shown as the reason nothing will go out.
    const blocked = schedule?.waiting && !schedule.waiting.startsWith('Ostatnie zgłoszenie')
    document.getElementById('next-report').textContent = !schedule ? 'brak danych' :
        blocked ? schedule.waiting :
        schedule.report && schedule.report > Date.now() ? remaining(schedule.report) : 'w ciągu minuty'
}

async function loadSchedule() {
    try {
        const response = await fetch('/cycle')
        if (!response.ok) throw Error()
        schedule = await response.json()
        prepareNow.disabled = posting || schedule.pending
    } catch {
        schedule = null
        prepareNow.disabled = posting
    }
    updateCountdowns()
}

prepareNow.onclick = async () => {
    posting = true
    prepareNow.disabled = true
    try {
        const status = await (await fetch('/cycle')).json()
        if (status.waiting) {
            feedback.textContent = status.waiting
            return
        }
        const response = await fetch('/cycle/prepare', {method:'POST'})
        if (!response.ok) throw Error()
        feedback.textContent = 'Zlecono przygotowanie szkicu. Aktualny wynik zobaczysz w kolejce.'
    } catch {
        feedback.textContent = 'Nie udało się uruchomić przygotowania. Spróbuj ponownie.'
    } finally {
        posting = false
        await loadSchedule()
    }
}

setInterval(updateCountdowns, 1000)
setInterval(loadSchedule, 5000)
loadSchedule()
