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
    // The limit only counts down while it applies; afterwards a prepared case may go out at once.
    document.getElementById('next-report').textContent = !schedule ? 'brak danych' :
        schedule.report && schedule.report > Date.now() ? remaining(schedule.report) : 'możliwe teraz'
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
