const cases = document.querySelector('#cases')
function add(parent, tag, text = '') {
    const node = document.createElement(tag)
    node.textContent = text
    parent.append(node)
    return node
}
function copyButton(parent, text) {
    const button = add(parent,'button')
    button.type = 'button'
    button.className = 'copy-title'
    button.title = 'Kopiuj „'+text+'”'
    button.setAttribute('aria-label',button.title)
    button.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" ' +
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2"/>' +
        '<path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>'
    button.onclick = async () => {
        try {
            await navigator.clipboard.writeText(text)
            button.title = 'Skopiowano'
        } catch {
            button.title = 'Nie udało się skopiować'
        }
        button.dataset.copied = button.title === 'Skopiowano' ? 'yes' : 'no'
        setTimeout(()=>{
            button.title = 'Kopiuj „'+text+'”'
            delete button.dataset.copied
        },1500)
    }
}
function locationInfo(picker,row,checks,applyHint) {
    const section = add(picker,'section')
    section.className = 'location-info'
    const result = add(section,'div')
    result.setAttribute('role','status')
    const coordinates = add(section,'details')
    const summary = add(coordinates,'summary')
    const lines = row.photos.map((p,i) => {
        const gps = p.gps ? p.gps.lat.toFixed(6)+', '+p.gps.lon.toFixed(6) : 'Brak GPS'
        return add(coordinates,'div','Zdjęcie '+(i+1)+' · '+gps)
    })
    let request = 0
    async function update() {
        const version = ++request
        if (row.street) return
        applyHint(null)
        const photos = row.photos.filter((p,i) => checks[i].checked)
        const fixes = photos.filter(p => p.gps)
        lines.forEach((line,i) => line.hidden = !checks[i].checked)
        summary.textContent = 'GPS · '+fixes.length+' z '+photos.length+' zdjęć'
        result.replaceChildren()
        if (!photos.length || photos.length > 5) {
            result.textContent = 'Wybierz od 1 do 5 zdjęć.'
            return
        }
        if (!fixes.length) {
            result.textContent = 'Brak GPS na wybranych zdjęciach. Wybierz zatokę ręcznie.'
            return
        }
        const {lat,lon} = fixes[0].gps
        summary.textContent += ' · '+lat.toFixed(6)+', '+lon.toFixed(6)
        try {
            const response = await fetch('/queue/'+row.id+'/bay-hint',{
                method:'POST',headers:{'Content-Type':'application/json'},
                body:JSON.stringify(photos.map(p=>p.asset))
            })
            if (!response.ok) throw Error()
            const hint = await response.json()
            if (version !== request) return
            if (hint.bay) {
                add(result,'span','Zatoka '+hint.bay+' · '+hint.votes+' z '+hint.nearby+' najbliższych potwierdzeń')
                if (applyHint(hint.bay)) {
                    add(result,'span',' · Wybrano z GPS. Możesz zmienić zatokę na mapie lub liście.')
                } else {
                    const use = add(result,'button','Wybierz zatokę '+hint.bay)
                    use.type = 'button'
                    use.onclick = () => picker.querySelector('[data-bay="'+hint.bay+'"]').click()
                }
            } else if (hint.reason === 'learning') {
                result.textContent = 'Potwierdzone parkowania w promieniu 25 m: '+hint.nearby+' z 3 potrzebnych do podpowiedzi.'
            } else if (hint.reason === 'spread') {
                result.textContent = 'Lokalizacje zdjęć są zbyt rozproszone. Sprawdź grupowanie.'
            } else {
                result.textContent = 'GPS nie wskazuje jednoznacznie zatoki. Wybierz ją ręcznie.'
            }
        } catch {
            if (version === request) result.textContent = 'Podpowiedź GPS jest niedostępna. Wybierz zatokę ręcznie.'
        }
    }
    checks.forEach(check => check.addEventListener('change',update))
    picker.addEventListener('locationchange',update)
}

/** Splits one REVIEW case into two: the user decides per photo whether it stays or goes to a new case. */
function openSplit(row) {
    const modal = document.querySelector('#split-modal')
    const list = modal.querySelector('.split-photos')
    const summary = modal.querySelector('.split-summary')
    const confirmButton = modal.querySelector('.split-confirm')
    modal.querySelector('#split-title').textContent = 'Rozdziel sprawę #'+row.id
    list.replaceChildren()
    const sides = row.photos.map(p => 'stay')
    function update() {
        const moved = sides.filter(side => side === 'new').length
        const ok = moved >= 1 && moved <= sides.length - 1
        summary.textContent = 'Zostaje w #'+row.id+': '+(sides.length - moved)+' · Nowa sprawa: '+moved+
            (ok ? '' : ' · w każdej sprawie musi być co najmniej jedno zdjęcie')
        confirmButton.disabled = !ok
    }
    const cards = []
    const zoom = document.querySelector('#split-zoom')
    const zoomRadios = []
    /** One place changes a photo's side, so the card, the zoomed view and the summary always agree. */
    function setSide(i, side) {
        sides[i] = side
        cards[i].dataset.side = side
        for (const radio of cards[i].querySelectorAll('input')) radio.checked = radio.value === side
        for (const radio of zoomRadios) if (radio.dataset.index === String(i)) radio.checked = radio.value === side
        update()
    }
    function choice(parent, i, name) {
        const group = add(parent,'div')
        group.setAttribute('role','radiogroup')
        group.setAttribute('aria-label','Zdjęcie '+row.photos[i].date)
        const radios = []
        for (const [side,text] of [['stay','Zostaje w #'+row.id],['new','Nowa sprawa']]) {
            const label = add(group,'label')
            const radio = add(label,'input')
            radio.type = 'radio'
            radio.name = name
            radio.value = side
            radio.dataset.index = String(i)
            radio.checked = sides[i] === side
            label.append(text)
            radio.onchange = () => setSide(i,side)
            radios.push(radio)
        }
        return radios
    }
    function openZoom(i) {
        zoom.querySelector('img').src = '/image?asset='+encodeURIComponent(row.photos[i].asset)
        zoom.querySelector('img').alt = 'Zdjęcie '+row.photos[i].date
        zoom.querySelector('.split-zoom-date').textContent = row.photos[i].date
        const holder = zoom.querySelector('.split-zoom-choice')
        holder.replaceChildren()
        zoomRadios.length = 0
        zoomRadios.push(...choice(holder,i,'split-zoom'))
        zoom.showModal()
    }
    row.photos.forEach((photo,i) => {
        const card = add(list,'div')
        card.className = 'split-card'
        card.dataset.side = 'stay'
        cards.push(card)
        const thumb = add(card,'button')
        thumb.type = 'button'
        thumb.className = 'split-thumb'
        thumb.title = 'Powiększ zdjęcie'
        const img = add(thumb,'img')
        img.src = '/image?asset='+encodeURIComponent(photo.asset)
        img.alt = 'Powiększ zdjęcie '+photo.date
        img.loading = 'lazy'
        thumb.onclick = () => openZoom(i)
        add(card,'small',photo.date)
        choice(card,i,'split-'+i)
    })
    update()
    modal.querySelector('.split-cancel').onclick = () => modal.close()
    confirmButton.onclick = async () => {
        confirmButton.disabled = true
        const body = {action:'SPLIT',revision:row.revision,photos:row.photos.filter((p,i) => sides[i] === 'new').map(p => p.asset)}
        const res = await fetch('/queue/'+row.id,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
        if (!res.ok) {
            confirmButton.disabled = false
            return alert('Nie rozdzielono. Odśwież kolejkę i spróbuj ponownie.')
        }
        // Brand and plate of both cases are recognised again in the background and appear after a refresh.
        summary.textContent = 'Rozdzielono. Marka i rejestracja obu spraw są rozpoznawane ponownie w tle. Odśwież panel za kilka minut.'
        setTimeout(() => location.reload(),2500)
    }
    modal.showModal()
}

/** Shows a photo large, with the bay map next to it. Picking a bay (or clicking outside) closes the modal. */
function openPhoto(href, select, bays) {
    const modal = document.querySelector('#photo-modal')
    const map = modal.querySelector('#photo-modal-map')
    modal.querySelector('#photo-modal-img').src = href
    map.replaceChildren()
    if (select) {
        const picker = document.querySelector('#bay-map').content.firstElementChild.cloneNode(true)
        picker.querySelector('.building-choice').remove()
        picker.querySelector('p').textContent = 'Wybierz zatokę, aby zamknąć podgląd.'
        const options = bays.map((b,i) => ({...b,index:String(i)}))
        const current = options.find(b => b.index === select.value)?.bay
        for (const marker of picker.querySelectorAll('[data-bay]')) {
            const number = Number(marker.dataset.bay)
            const choices = options.filter(b => b.bay === number)
            if (!choices.length) {
                marker.hidden = true
                continue
            }
            const address = choices.map(b=>b.building).join(' / ')
            marker.querySelector('span').textContent = 'Nr '+address+(choices[0].side ? '\n'+choices[0].side : '')
            marker.setAttribute('aria-label','Zatoka '+number+', Opacka '+address+' '+choices[0].side)
            marker.setAttribute('aria-pressed',String(number === current))
            marker.onclick = () => {
                // With several buildings the choice is made in the case itself.
                select.value = choices.length === 1 ? choices[0].index : ''
                select.dispatchEvent(new CustomEvent('change',{detail:number}))
                modal.close()
            }
        }
        map.append(picker)
    }
    modal.classList.toggle('with-map',Boolean(select))
    modal.showModal()
}
if (typeof document !== 'undefined') {
    const modal = document.querySelector('#photo-modal')
    modal.addEventListener('click',event => { if (event.target === modal) modal.close() })
    modal.querySelector('#photo-modal-close').onclick = () => modal.close()
    const split = document.querySelector('#split-modal')
    split.addEventListener('click',event => { if (event.target === split) split.close() })
    const zoom = document.querySelector('#split-zoom')
    zoom.addEventListener('click',event => { if (event.target === zoom) zoom.close() })
    zoom.querySelector('.split-zoom-close').onclick = () => zoom.close()
}

function bayPicker(grid, select, bays, row, checks) {
    const picker = document.querySelector('#bay-map').content.firstElementChild.cloneNode(true)
    grid.append(picker)
    picker.append(select.parentElement)
    const markers = picker.querySelectorAll('[data-bay]')
    const buildings = picker.querySelector('.building-choice')
    const options = bays.map((b,i) => ({...b,index:String(i)}))
    function highlight(number) {
        for (const marker of markers) {
            marker.setAttribute('aria-pressed',String(Number(marker.dataset.bay) === number))
        }
        const choices = options.filter(b => b.bay === number)
        buildings.hidden = choices.length < 2
        buildings.replaceChildren()
        if (!buildings.hidden) {
            add(buildings,'span','Wybierz numer budynku')
            for (const choice of choices) {
                const button = add(buildings,'button','Nr '+choice.building)
                button.type = 'button'
                button.setAttribute('aria-pressed',String(select.value === choice.index))
                button.onclick = () => {
                    select.value = choice.index
                    select.dispatchEvent(new CustomEvent('change',{detail:number}))
                    select.focus()
                }
            }
        }
    }
    const selectedNumber = () => options.find(b => b.index === select.value)?.bay
    select.onchange = event => highlight(selectedNumber() ?? (event.detail?.gpsBay ?? event.detail))
    for (const marker of markers) {
        const number = Number(marker.dataset.bay)
        const choices = options.filter(b => b.bay === number)
        if (!choices.length) {
            marker.hidden = true
            continue
        }
        const address = choices.map(b=>b.building).join(' / ')
        const side = choices[0].side
        marker.querySelector('span').textContent = 'Nr '+address+(side ? '\n'+side : '')
        marker.setAttribute('aria-label','Zatoka '+number+', Opacka '+address+' '+side)
        marker.onclick = () => {
            if (choices.length === 1) select.value = choices[0].index
            else if (selectedNumber() !== number) select.value = ''
            select.dispatchEvent(new CustomEvent('change',{detail:number}))
            if (choices.length > 1) buildings.querySelector('button').focus()
        }
    }
    let manual = Boolean(row.bay || select.value)
    select.addEventListener('change', event => {
        if (event.isTrusted || typeof event.detail === 'number') manual = true
    })
    highlight(selectedNumber())
    locationInfo(picker,row,checks,number => {
        if (manual) return false
        const choices = options.filter(b => b.bay === number)
        select.value = choices.length === 1 ? choices[0].index : ''
        highlight(number)
        // Keep validation in sync without treating a GPS selection as a manual edit.
        select.dispatchEvent(new CustomEvent('change',{detail:{gpsBay:number}}))
        return choices.length > 0
    })
    return picker
}

function locationControls(grid, picker, bay, row) {
    const panel = add(grid,'div')
    grid.insertBefore(panel,picker)
    panel.className = 'bay-picker'
    picker.classList.remove('bay-picker')
    panel.append(picker)
    const custom = add(panel,'section')
    add(custom,'h3','Lokalizacja inna niż Opacka')
    const address = add(custom,'p')
    const link = add(panel,'a')
    link.href = '#location-modal'
    link.className = 'location-link'
    const message = add(panel,'p')
    message.className = 'field-error'
    message.setAttribute('role','status')

    function refresh() {
        picker.hidden = Boolean(row.street)
        custom.hidden = !row.street
        address.textContent = [row.street,row.customBuilding].filter(Boolean).join(' ')
        link.textContent = row.street ? 'cofnij lokalizację do Opackiej' : 'zmień lokalizację na inną niż Opacka'
        bay.dispatchEvent(new Event('change'))
        picker.dispatchEvent(new Event('locationchange'))
    }
    refresh()

    async function save(action, street = '', building = '') {
        const response = await fetch('/queue/'+row.id,{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify({action,revision:row.revision,street,building})})
        if (!response.ok) throw Error()
        row.revision++
        row.street = street
        row.customBuilding = building
        refresh()
    }

    const error = 'Nie udało się zapisać lokalizacji. Sprawdź połączenie i odśwież kolejkę.'
    let saving = false
    link.onclick = async event => {
        event.preventDefault()
        if (saving) return
        message.textContent = ''
        if (row.street) {
            saving = true
            try { await save('RESET_LOCATION') }
            catch { message.textContent = error }
            finally { saving = false }
            return
        }
        const modal = document.querySelector('#location-modal')
        const form = modal.querySelector('form')
        const status = form.querySelector('[role=status]')
        const submit = form.querySelector('[type=submit]')
        const cancel = form.querySelector('.location-cancel')
        form.reset()
        status.textContent = ''
        cancel.onclick = () => modal.close()
        modal.oncancel = event => { if (saving) event.preventDefault() }
        form.onsubmit = async event => {
            event.preventDefault()
            const street = form.elements.street.value.trim()
            const building = form.elements.building.value.trim()
            if (!street || !building) {
                status.textContent = 'Podaj ulicę i numer budynku.'
                form.elements[street ? 'building' : 'street'].focus()
                return
            }
            saving = submit.disabled = cancel.disabled = true
            try {
                await save('SET_LOCATION',street,building)
                modal.close()
                link.focus()
            } catch { status.textContent = error }
            finally { saving = submit.disabled = cancel.disabled = false }
        }
        modal.showModal()
    }
}

const states = {DONE:'Zakończone · GCK i Apple Photos', PHOTOS:'Wysłano do GCK · zdjęcia czekają w Apple Photos', REVIEW:'Do weryfikacji', READY:'Oczekujące na wysyłkę do GCK', OPENING:'Przygotowuję szkic w tle',
    DRAFT:'W trakcie weryfikacji zapisu w GCK', ERROR:'Nie udało się przygotować szkicu'}
let mergeMode = false
const startMerge = document.querySelector('#start-merge')
const submitMerge = document.querySelector('#submit-merge')
const mergeStatus = document.querySelector('#merge-status')

startMerge.onclick = () => {
    mergeMode = !mergeMode
    startMerge.setAttribute('aria-pressed',String(mergeMode))
    startMerge.textContent = mergeMode ? 'Anuluj łączenie' : 'Połącz sprawy'
    cases.classList.toggle('merge-mode',mergeMode)
    submitMerge.hidden = !mergeMode
    mergeStatus.hidden = !mergeMode
    mergeStatus.textContent = 'Zaznacz co najmniej dwie widoczne sprawy do weryfikacji.'
    if (!mergeMode) cases.querySelectorAll('.merge-checkbox input').forEach(input=>{ input.checked = false })
}

submitMerge.onclick = async () => {
    const inputs = [...cases.querySelectorAll('article:not([hidden]) .merge-checkbox input:checked:not(:disabled)')]
    if (inputs.length < 2) {
        mergeStatus.textContent = 'Zaznacz co najmniej dwie widoczne sprawy do weryfikacji.'
        return
    }
    const ids = inputs.map(input=>Number(input.value)).sort((a,b)=>a-b)
    if (!confirm('Połączyć sprawy '+ids.map(id=>'#'+id).join(', ')+' w sprawę #'+ids[0]+
        '? Wszystkie zdjęcia zostaną przeniesione. Zachowamy wpisane dane sprawy docelowej.')) return
    submitMerge.disabled = startMerge.disabled = true
    try {
        const response = await fetch('/queue/merge',{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify(Object.fromEntries(inputs.map(input=>[input.value,input.mergeRevision])))})
        if (!response.ok) {
            mergeStatus.textContent = response.status === 409 ? 'Sprawy zmieniły się. Odśwież panel i zaznacz je ponownie.' :
                'Nie udało się połączyć spraw.'
            return
        }
        const result = await response.json()
        location.hash = 'sprawa-'+result.id
        location.reload()
    } catch {
        mergeStatus.textContent = 'Nie udało się sprawdzić wyniku. Odśwież panel przed ponowieniem.'
    } finally {
        submitMerge.disabled = startMerge.disabled = false
    }
}

async function show() {
    const {rows,bays,defaults} = await (await fetch('/queue')).json()
    renderOverview(rows)
    cases.textContent = rows.length ? '' : 'Brak aktywnych spraw.'
    for (const row of rows) {
        const box = add(cases,'article')
        box.id = 'sprawa-'+row.id
        box.dataset.state = row.state
        box.dataset.brand = brandKind(row)
        box.dataset.tempHidden = row.hiddenReason ? 'yes' : 'no'
        function caseHeading() {
            const heading = add(box,'div')
            heading.className = 'case-heading'
            const selection = add(heading,'label')
            selection.className = 'merge-checkbox'
            const checkbox = add(selection,'input')
            checkbox.type = 'checkbox'
            checkbox.value = row.id
            checkbox.disabled = row.state !== 'REVIEW' || Boolean(row.hiddenReason)
            checkbox.setAttribute('aria-label','Zaznacz sprawę #'+row.id+' do połączenia')
            Object.defineProperty(checkbox,'mergeRevision',{get:()=>row.revision})
            const title = 'Sprawa #'+row.id
            add(heading,'h3',title)
            copyButton(heading,title)
            const status = add(heading,'span',states[row.state])
            status.className = 'case-state'
            status.dataset.state = row.state
            return status
        }
        caseHeading()
        if (row.hiddenReason) add(box,'p','Ukryte tymczasowo: '+row.hiddenReason).className = 'hidden-reason'
        if (row.state === 'ERROR') {
            const reason = row.failureStage
            const history = ['czas ostatniego zgłoszenia','Brak zgłoszeń do sprawdzenia',
                'Nieczytelna data w historii GCK','Historia GCK nie jest posortowana od najnowszych']
            if (history.includes(reason)) {
                add(box,'p','GCK nie pozwoliło potwierdzić, kiedy wysłano ostatnie zgłoszenie. Szkic zatrzymano, żeby zachować limit 65 minut.')
                if (reason !== history[0]) add(box,'p',reason+'.')
                add(box,'p','Otwórz „Moje zgłoszenia” w GCK. Napisz, czy widzisz listę i w jakim formacie jest data pierwszego wpisu. Jeśli lista jest pusta, napisz „lista pusta”. Wystarczy sama data, bez danych zgłoszenia.')
                const historyLink = add(box,'a','Otwórz Moje zgłoszenia w GCK')
                historyLink.href = 'https://zglos.gdansk.pl/mcity/incidents/list/user'
                historyLink.target = '_blank'
                historyLink.rel = 'noopener noreferrer'
            } else if (reason === 'logowanie') {
                add(box,'p','Nie udało się zalogować do GCK. Sprawdź, czy możesz zalogować się samodzielnie w Chrome. Jeśli GCK pokazuje dodatkowy krok logowania, podaj jego nazwę. Nie podawaj hasła.')
            } else {
                add(box,'p',reason ? 'Przygotowanie zatrzymało się na etapie „'+reason+'”.' : 'Nie udało się przygotować formularza GCK.')
                add(box,'p','Kliknij „Ponów przygotowanie”. Jeśli błąd wróci, podaj komunikat z tej karty.')
            }
        }
        const review = row.state === 'REVIEW'
        const grid = review ? add(box,'div') : box
        if (review) grid.className = 'review-grid'
        const details = review ? add(grid,'div') : box
        const gallery = add(details,'div')
        gallery.className = 'gallery'
        const checks = row.photos.map(p => {
            const label = add(gallery,'label')
            const link = add(label,'a')
            link.target = '_blank'
            link.href = '/image?asset='+encodeURIComponent(p.asset)
            link.onclick = event => {
                event.preventDefault()
                openPhoto(link.href,review && !row.street ? bay : null,bays)
            }
            const img = add(link,'img')
            img.loading = 'lazy'
            img.src = link.href
            img.alt = 'Powiększ zdjęcie'
            const check = add(label,'input')
            check.type = 'checkbox'
            check.checked = p.selected
            check.disabled = !review
            label.append(p.date + (p.oversized ? ' · ponad 200 MB' : ''))
            return check
        })
        const fields = add(details,'div')
        fields.className = 'fields'
        function input(name,value,tag='input') {
            const el = add(add(fields,'label',name),tag)
            el.value = value || ''
            el.disabled = !review
            return el
        }
        const brand = input('Marka',row.brand)
        brand.placeholder = 'Marka samochodu'
        brand.maxLength = 60
        brand.addEventListener('input',()=>{
            if (brand.value.trim()) showFieldError(brand,null,'error-'+row.id+'-brand')
        })
        if (review) {
            const rowControls = add(fields,'div')
            rowControls.className = 'brand-row'
            rowControls.append(brand.parentElement)
            const save = add(rowControls,'button','Zapisz markę')
            const recognize = add(rowControls,'button','Rozpoznaj automatycznie')
            recognize.className = 'recognize'
            const newPlate = add(rowControls,'button','Szukaj tablicy od nowa')
            newPlate.className = 'recognize-plate'
            const message = add(rowControls,'span')
            message.setAttribute('role','status')
            save.onclick = async () => {
                const value = brand.value.trim()
                if (!value) {
                    showFieldError(brand,'Wpisz markę pojazdu.','error-'+row.id+'-brand')
                    brand.focus()
                    brand.scrollIntoView({block:'center'})
                    return
                }
                save.disabled = true
                try {
                    const res = await fetch('/queue/'+row.id,{method:'POST',headers:{'Content-Type':'application/json'},
                        body:JSON.stringify({action:'BRAND',revision:row.revision,brand:value})})
                    if (!res.ok) throw Error()
                    row.revision++
                    if (value.toLowerCase() !== (row.brand || '').toLowerCase()) row.brandSource = 'MANUAL'
                    row.brand = value
                    box.dataset.brand = brandKind(row)
                    applyStatusFilter()
                    message.textContent = 'Zapisano markę: '+value
                } catch {
                    message.textContent = 'Sprawdź połączenie i odśwież kolejkę przed ponowieniem.'
                } finally { save.disabled = false }
            }
        }
        const plate = input('Rejestracja',formatPlate(row.plate))
        if (review) {
            const recognize = brand.closest('.brand-row').querySelector('.recognize')
            const newPlate = brand.closest('.brand-row').querySelector('.recognize-plate')
            const message = brand.closest('.brand-row').querySelector('[role=status]')
            const run = async fresh => {
                recognize.disabled = newPlate.disabled = true
                message.textContent = 'Rozpoznaję… to może potrwać kilka minut.'
                try {
                    const res = await fetch('/queue/'+row.id+'/recognize?freshPlate='+fresh,{method:'POST'})
                    if (!res.ok) throw Error()
                    const found = await res.json()
                    row.revision = found.revision
                    if (!brand.value.trim()) brand.value = found.brand
                    if (found.brand && !row.brand) {
                        row.brand = found.brand
                        row.brandSource = 'AUTO'
                        box.dataset.brand = brandKind(row)
                        applyStatusFilter()
                    }
                    if (found.plate && (fresh || !plate.value.trim())) plate.value = formatPlate(found.plate)
                    brand.dispatchEvent(new Event('input'))
                    message.textContent = found.brand || found.plate
                        ? 'Rozpoznano: '+[found.brand,formatPlate(found.plate)].filter(Boolean).join(' · ')+'. Sprawdź przed zatwierdzeniem.'
                        : 'Nie udało się rozpoznać. Wpisz markę ręcznie.'
                } catch {
                    message.textContent = 'Rozpoznawanie nie powiodło się. Sprawdź komunikat u góry strony albo wpisz markę ręcznie.'
                } finally { recognize.disabled = newPlate.disabled = false }
            }
            recognize.onclick = () => run(false)
            newPlate.onclick = () => run(true)
        }
        if (review) platePreview(fields,plate,row,gallery)
        const bay = input('Zatoka · Opacka',null,'select')
        add(bay,'option','Wybierz…').value = ''
        bays.forEach((b,i) => {
            const opt = add(bay,'option',b.bay+' · nr '+b.building+' '+b.side)
            opt.value = i
            opt.selected = row.bay === b.bay && row.building === b.building
        })
        if (review) locationControls(grid,bayPicker(grid,bay,bays,row,checks),bay,row)
        else if (row.street) {
            bay.parentElement.remove()
            add(fields,'p','Lokalizacja inna niż Opacka · '+row.street+' '+row.customBuilding)
        }
        const hours = input('Godzina / zakres',row.hours)
        const selected = () => row.photos.filter((p,i) => checks[i].checked)
        function times() {
            const dates = selected().map(p => p.date.slice(11,16))
            hours.value = dates.length ? dates[0] === dates.at(-1) ? dates[0] : 'od '+dates[0]+' do '+dates.at(-1) : ''
        }
        if (!row.hours) times()
        checks.forEach(c => c.onchange = times)
        const description = input('Opis zgłoszenia',row.description ?? defaults.DESCRIPTION,'textarea')
        description.parentElement.className = 'incident-description'
        description.rows = 5
        description.maxLength = 4000
        if (review) {
            add(details,'p','Wybierz 1–5 zdjęć z jednego dnia. Kliknij zdjęcie, żeby je powiększyć.')
            add(details,'p',defaults.OFFENCE+' · Policja: '+defaults.POLICE+' · Zdjęcia własne: '+defaults.PERSONAL)
            add(details,'p','Adres korespondencyjny: '+defaults.ADDRESS)
        }
        const validate = review && validateReview({
            id:row.id,fields:{photos:checks[0],brand,plate,hours,bay,description},gallery,selected,
            buildingChoice:grid.querySelector('.building-choice'),customLocation:() => Boolean(row.street)
        })
        const footer = add(box,'footer')
        let target
        if (review) {
            target = add(footer,'select')
            target.setAttribute('aria-label','Przenieś do sprawy')
            add(target,'option','Nowa sprawa').value = 0
            rows.filter(r=>r.id!==row.id && r.state==='REVIEW').forEach(r=>{
                add(target,'option','#'+r.id+' '+r.brand+' '+formatPlate(r.plate)+' '+r.photos[0].date).value = r.id
            })
        }
        function button(text,action,question) {
            const btn = add(footer,'button',text)
            if (action === 'READY' || action === 'SENT') btn.className = 'primary-action'
            btn.onclick = async () => {
                if (action === 'READY' && !validate()) return
                if (question && !confirm(question)) return
                const body = {action,revision:row.revision}
                if (action === 'HIDE') {
                    const reason = prompt('Powód ukrycia tymczasowego:')
                    if (reason === null) return
                    if (!reason.trim()) return alert('Podaj powód ukrycia tymczasowego.')
                    body.reason = reason.trim().slice(0,200)
                }
                if (action === 'MOVE') {
                    body.target = Number(target.value)
                    body.photos = selected().map(p=>p.asset)
                    if (!body.photos.length || (!body.target && body.photos.length === checks.length))
                        return alert('Aby rozdzielić sprawę, wybierz część zdjęć.')
                }
                if (action === 'READY') {
                    Object.assign(body,row.street ? {} : bays[bay.value],{brand:brand.value,plate:plate.value,hours:hours.value,description:description.value,
                        photos:selected().map(p=>p.asset),confirmed:true})
                }
                const res = await fetch('/queue/'+row.id,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
                if (!res.ok) return alert('Nie zapisano. Sprawdź daty, dane i aktualność kolejki.')
                if (['MOVE','RETRY','REVIEW','HIDE','UNHIDE'].includes(action)) return location.reload()
                if (action === 'READY') {
                    row.revision++
                    box.replaceChildren()
                    row.state = 'READY'
                    box.dataset.state = row.state
                    // Confirming also ends a temporary hide.
                    row.hiddenReason = null
                    box.dataset.tempHidden = 'no'
                    if (body.brand.trim().toLowerCase() !== (row.brand || '').toLowerCase()) row.brandSource = 'MANUAL'
                    row.brand = body.brand.trim()
                    box.dataset.brand = brandKind(row)
                    caseHeading().setAttribute('role','status')
                    renderOverview(rows)
                    const address = row.street ? row.street+' '+row.customBuilding : 'Zatoka '+body.bay+' · Opacka '+body.building
                    add(box,'p',body.brand+' · '+formatPlate(body.plate)+' · '+address)
                    add(box,'p','Sprawa jest w kolejce. Po wgraniu zdjęć aplikacja kliknie „Zgłoś” i sprawdzi wynik w GCK.')
                    add(box,'a','Sprawdź pozycję w kolejce').href = '/kolejka.html#sprawa-'+row.id
                    footer.replaceChildren()
                    box.append(footer)
                    button('Wróć do weryfikacji','REVIEW','Wycofać sprawę z kolejki?')
                    return
                }
                box.remove()
                rows.splice(rows.indexOf(row),1)
                renderOverview(rows)
                if (!rows.length) cases.textContent = 'Brak aktywnych spraw.'
            }
        }
        if (review) {
            button('Potwierdź i przygotuj szkic','READY','Potwierdzasz opis, obserwację 2 min, odpowiedzi i wybrane zdjęcia? Przy następnym cyklu trafią do formularza GCK.')
            button('Przenieś zaznaczone','MOVE','Przenieść zdjęcia do wybranej sprawy? Odświeżenie usunie niezapisane zmiany pól.')
            if (row.photos.length > 1) {
                const split = add(footer,'button','Rozdziel na dwie sprawy')
                split.onclick = () => openSplit(row)
            }
            button('Pomiń','SKIP','Usunąć tę sprawę z kolejki?')
            if (row.hiddenReason) button('Cofnij ukrycie tymczasowe','UNHIDE')
            else button('Ukryj tymczasowo','HIDE')
        }
        if (row.state === 'ERROR') button('Ponów przygotowanie','RETRY')
        if (row.state === 'DRAFT') button('Oznacz jako zgłoszone','SENT','Czy GCK potwierdziło przyjęcie zgłoszenia?')
        if (['ERROR','READY','DRAFT'].includes(row.state)) button('Wróć do weryfikacji','REVIEW','Upewnij się, że nie wysłano zgłoszenia.')
    }
    applyStatusFilter()
    document.getElementById(location.hash.slice(1))?.scrollIntoView()
}
show().catch(()=>cases.textContent='Błąd odczytu kolejki. Odśwież stronę.')
