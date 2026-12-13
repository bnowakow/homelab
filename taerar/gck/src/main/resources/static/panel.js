const main = document.querySelector('main')
function add(parent, tag, text = '') {
    const node = document.createElement(tag)
    node.textContent = text
    parent.append(node)
    return node
}
const states = {REVIEW:'Do weryfikacji', READY:'W kolejce do Chrome', OPENING:'Otwieram Chrome',
    DRAFT:'Szkic w Chrome · sprawdź wynik', ERROR:'Błąd przygotowania · sprawdź log'}
async function show() {
    const {rows,bays,defaults} = await (await fetch('/queue')).json()
    main.textContent = rows.length ? '' : 'Brak spraw do weryfikacji.'
    for (const row of rows) {
        const box = add(main,'article')
        add(box,'h2','#'+row.id+' · '+states[row.state])
        const gallery = add(box,'div')
        gallery.className = 'gallery'
        const review = row.state === 'REVIEW'
        const checks = row.photos.map(p => {
            const label = add(gallery,'label')
            const link = add(label,'a')
            link.target = '_blank'
            link.href = '/image?asset='+encodeURIComponent(p.asset)
            const img = add(link,'img')
            img.loading = 'lazy'
            img.src = link.href
            img.alt = 'Otwórz zdjęcie'
            const check = add(label,'input')
            check.type = 'checkbox'
            check.checked = p.selected
            check.disabled = !review
            label.append(p.date)
            return check
        })
        const fields = add(box,'div')
        fields.className = 'fields'
        function input(name,value,tag='input') {
            const el = add(add(fields,'label',name),tag)
            el.value = value || ''
            el.disabled = !review
            return el
        }
        const brand = input('Marka',row.brand)
        const plate = input('Rejestracja',row.plate)
        const bay = input('Zatoka · Opacka',null,'select')
        add(bay,'option','Wybierz…').value = ''
        bays.forEach((b,i) => {
            const opt = add(bay,'option',b.bay+' · nr '+b.building+' '+b.side)
            opt.value = i
            opt.selected = row.bay === b.bay && row.building === b.building
        })
        const hours = input('Godzina / zakres',row.hours)
        const selected = () => row.photos.filter((p,i) => checks[i].checked)
        function times() {
            const dates = selected().map(p => p.date.slice(11,16))
            hours.value = dates.length ? dates[0] === dates.at(-1) ? dates[0] : 'od '+dates[0]+' do '+dates.at(-1) : ''
        }
        if (!row.hours) times()
        checks.forEach(c => c.onchange = times)
        if (review) {
            add(box,'p','Wybierz 1–5 zdjęć z jednego dnia. Kliknij zdjęcie, żeby je powiększyć.')
            add(box,'p',defaults.DESCRIPTION)
            add(box,'p',defaults.OFFENCE+' · Policja: '+defaults.POLICE+' · Zdjęcia własne: '+defaults.PERSONAL)
            add(box,'p','Adres korespondencyjny: '+defaults.ADDRESS)
        }
        const footer = add(box,'footer')
        let target
        if (review) {
            target = add(footer,'select')
            target.setAttribute('aria-label','Przenieś do sprawy')
            add(target,'option','Nowa sprawa').value = 0
            rows.filter(r=>r.id!==row.id && r.state==='REVIEW').forEach(r=>{
                add(target,'option','#'+r.id+' '+r.brand+' '+r.plate+' '+r.photos[0].date).value = r.id
            })
        }
        function button(text,action,question) {
            const btn = add(footer,'button',text)
            btn.onclick = async () => {
                if (question && !confirm(question)) return
                const body = {action,revision:row.revision}
                if (action === 'MOVE') {
                    body.target = Number(target.value)
                    body.photos = selected().map(p=>p.asset)
                    if (!body.photos.length || (!body.target && body.photos.length === checks.length))
                        return alert('Aby rozdzielić sprawę, wybierz część zdjęć.')
                }
                if (action === 'READY') {
                    if (!brand.value.trim() || !plate.value.trim() || !hours.value.trim() || !bay.value ||
                        selected().length < 1 || selected().length > 5)
                        return alert('Sprawdź markę, numer, zatokę, czas i liczbę zdjęć.')
                    Object.assign(body,bays[bay.value],{brand:brand.value,plate:plate.value,hours:hours.value,
                        photos:selected().map(p=>p.asset),confirmed:true})
                }
                const res = await fetch('/queue/'+row.id,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
                if (!res.ok) return alert('Nie zapisano. Sprawdź daty, dane i aktualność kolejki.')
                if (action === 'MOVE') return location.reload()
                box.remove()
                if (!main.children.length) location.reload()
            }
        }
        if (review) {
            button('Potwierdź i przygotuj szkic','READY','Potwierdzasz opis, obserwację 2 min, odpowiedzi i wybrane zdjęcia? Przy następnym cyklu trafią do formularza GCK.')
            button('Przenieś zaznaczone','MOVE','Przenieść zdjęcia do wybranej sprawy? Odświeżenie usunie niezapisane zmiany pól.')
            button('Pomiń','SKIP','Usunąć tę sprawę z kolejki?')
        }
        if (row.state === 'DRAFT') button('Oznacz jako zgłoszone','SENT','Czy GCK potwierdziło przyjęcie zgłoszenia?')
        if (['ERROR','READY','DRAFT'].includes(row.state)) button('Wróć do weryfikacji','REVIEW','Upewnij się, że nie wysłano zgłoszenia. Zamknij poprzedni szkic.')
    }
}
show().catch(()=>main.textContent='Błąd odczytu kolejki. Odśwież stronę.')
