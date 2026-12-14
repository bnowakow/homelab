const statusGroups = {review:'REVIEW', ready:'READY', chrome:'chrome', error:'ERROR', photos:'PHOTOS', done:'DONE'}

/** Temporarily hidden cases show up only under the HIDDEN filter. */
function matchesStatus(filter, state, tempHidden = false) {
    if (filter === 'HIDDEN') return tempHidden
    if (tempHidden) return false
    return !filter || (filter === 'chrome' ? ['OPENING','DRAFT'].includes(state) : filter === state)
}

/** EMPTY needs a brand, MANUAL was corrected in the panel, AUTO is the automatic proposal. */
function brandKind(row) {
    return !row.brand ? 'EMPTY' : row.brandSource === 'MANUAL' ? 'MANUAL' : 'AUTO'
}

function matchesBrand(filter, kind) {
    return !filter || filter === kind
}

function applyStatusFilter() {
    const filter = document.querySelector('#status-filter').value
    const brandFilter = document.querySelector('#brand-filter').value
    const cards = [...document.querySelectorAll('#cases > [data-state], #queue > [data-state]')]
    for (const card of cards) card.hidden = !matchesStatus(filter,card.dataset.state,card.dataset.tempHidden === 'yes') ||
        !matchesBrand(brandFilter,card.dataset.brand)
    document.querySelector('#filter-empty').hidden = !(filter || brandFilter) || cards.some(card=>!card.hidden)
    for (const tile of document.querySelectorAll('.overview button[data-group]')) {
        const selected = statusGroups[tile.dataset.group]
        tile.setAttribute('aria-pressed', String(filter === selected ||
            (selected === 'chrome' && matchesStatus(selected,filter))))
    }
}

function renderOverview(rows) {
    for (const [group, filter] of Object.entries(statusGroups)) {
        const count = rows.filter(row=>matchesStatus(filter,row.state,Boolean(row.hiddenReason))).length
        const value = document.getElementById('count-'+group)
        value.textContent = count
        value.closest('.metric-value').style.setProperty('--share', (rows.length ? count / rows.length * 100 : 0)+'%')
    }
    applyStatusFilter()
}

const FILTERS_KEY = 'gck.filters'

/** Without a saved choice the panel starts on "Do weryfikacji"; a saved choice (even "all") always wins. */
function loadFilters(storage) {
    try {
        const saved = JSON.parse(storage.getItem(FILTERS_KEY))
        if (saved && typeof saved.status === 'string' && typeof saved.brand === 'string') return saved
    } catch { /* No usable saved choice. */ }
    return {status:'REVIEW', brand:''}
}

if (typeof document !== 'undefined') {
    const filter = document.querySelector('#status-filter')
    const brand = document.querySelector('#brand-filter')
    const apply = () => {
        try { localStorage.setItem(FILTERS_KEY,JSON.stringify({status:filter.value,brand:brand.value})) } catch { /* Private mode: not remembered. */ }
        applyStatusFilter()
    }
    const initial = loadFilters(localStorage)
    filter.value = [...filter.options].some(o => o.value === initial.status) ? initial.status : 'REVIEW'
    brand.value = [...brand.options].some(o => o.value === initial.brand) ? initial.brand : ''
    filter.addEventListener('change',apply)
    brand.addEventListener('change',apply)
    document.querySelector('#show-all').addEventListener('click',()=>{
        filter.value = ''
        brand.value = ''
        apply()
    })
    for (const tile of document.querySelectorAll('.overview button[data-group]')) {
        tile.addEventListener('click',()=>{
            const selected = statusGroups[tile.dataset.group]
            filter.value = filter.value === selected ? '' : selected
            apply()
        })
    }
}
