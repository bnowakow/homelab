// Errors the app could not resolve itself. Dismissing one also lets the app retry it.
async function showNotices() {
    const box = document.querySelector('#notices')
    if (!box) return
    let notices = []
    try { notices = await (await fetch('/notices')).json() } catch { return }
    box.replaceChildren(...notices.map(notice => {
        const item = document.createElement('div')
        item.className = 'notice'
        item.setAttribute('role','alert')
        const text = document.createElement('p')
        text.textContent = notice.message+' ('+notice.raised+')'
        const button = document.createElement('button')
        button.type = 'button'
        button.textContent = notice.key.startsWith('archive-') ? 'Ponów' : 'Zamknij'
        button.onclick = async () => {
            await fetch('/notices/'+encodeURIComponent(notice.key)+'/dismiss',{method:'POST'})
            showNotices()
        }
        item.append(text,button)
        return item
    }))
}
showNotices()
setInterval(showNotices,30000)
