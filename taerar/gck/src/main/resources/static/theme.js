const themeKey = 'gck.theme'
function setTheme(value) {
    document.documentElement.dataset.theme = ['light','dark'].includes(value) ? value : 'system'
}
try { setTheme(localStorage.getItem(themeKey)) } catch { setTheme('system') }
document.addEventListener('DOMContentLoaded',() => {
    const select = document.querySelector('#theme')
    select.value = document.documentElement.dataset.theme
    select.onchange = () => {
        setTheme(select.value)
        try { localStorage.setItem(themeKey,select.value) } catch { /* Current tab only. */ }
    }
})
