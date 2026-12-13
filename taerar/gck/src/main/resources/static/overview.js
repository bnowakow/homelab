function renderOverview(rows) {
    const groups = {
        review: ['REVIEW'],
        ready: ['READY'],
        chrome: ['OPENING', 'DRAFT'],
        error: ['ERROR']
    }
    for (const [group, states] of Object.entries(groups)) {
        const count = rows.filter(row=>states.includes(row.state)).length
        const value = document.getElementById('count-'+group)
        value.textContent = count
        value.closest('dd').style.setProperty('--share', (rows.length ? count / rows.length * 100 : 0)+'%')
    }
}
