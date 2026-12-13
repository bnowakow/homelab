function renderOverview(rows) {
    const groups = {
        review: ['REVIEW'],
        ready: ['READY'],
        chrome: ['OPENING', 'DRAFT'],
        error: ['ERROR']
    }
    for (const [group, states] of Object.entries(groups)) {
        document.getElementById('count-'+group).textContent = rows.filter(row=>states.includes(row.state)).length
    }
}
