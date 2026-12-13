const statusGroups = {review:'REVIEW', ready:'READY', chrome:'chrome', error:'ERROR'}

function matchesStatus(filter, state) {
    return !filter || (filter === 'chrome' ? ['OPENING','DRAFT'].includes(state) : filter === state)
}

function applyStatusFilter() {
    const filter = document.querySelector('#status-filter').value
    const cards = [...document.querySelectorAll('#cases > [data-state], #queue > [data-state]')]
    for (const card of cards) card.hidden = !matchesStatus(filter,card.dataset.state)
    document.querySelector('#filter-empty').hidden = !filter || cards.some(card=>!card.hidden)
    for (const tile of document.querySelectorAll('.overview button[data-group]')) {
        const selected = statusGroups[tile.dataset.group]
        tile.setAttribute('aria-pressed', String(filter === selected ||
            (selected === 'chrome' && matchesStatus(selected,filter))))
    }
}

function renderOverview(rows) {
    for (const [group, filter] of Object.entries(statusGroups)) {
        const count = rows.filter(row=>matchesStatus(filter,row.state)).length
        const value = document.getElementById('count-'+group)
        value.textContent = count
        value.closest('.metric-value').style.setProperty('--share', (rows.length ? count / rows.length * 100 : 0)+'%')
    }
    applyStatusFilter()
}

if (typeof document !== 'undefined') {
    const filter = document.querySelector('#status-filter')
    filter.addEventListener('change',applyStatusFilter)
    for (const tile of document.querySelectorAll('.overview button[data-group]')) {
        tile.addEventListener('click',()=>{
            const selected = statusGroups[tile.dataset.group]
            filter.value = filter.value === selected ? '' : selected
            applyStatusFilter()
        })
    }
}
