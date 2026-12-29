// Plates are stored without spaces (that is how they are compared); people see them as on the plate:
// the 2-3 letter county prefix, a space, the rest ("GTC 50180"). Anything else stays as it is.
function formatPlate(value) {
    const m = /^([A-Z]{2,3})([0-9][A-Z0-9]{2,5})$/.exec((value || '').toUpperCase().replace(/[^A-Z0-9]/g,''))
    return m ? m[1] + ' ' + m[2] : (value || '')
}

// Normalized, top-left image coordinates. Preserve the photographed characters.
function plateBox(r) {
    const x = Math.max(0, r.x - r.width * .12)
    const y = Math.max(0, r.y - r.height * .18)
    return {x, y, width:Math.min(1,r.x + r.width * 1.05) - x,
        height:Math.min(1,r.y + r.height * 1.18) - y}
}

function plateScore(region,expected) {
    const text = region.text
    // Put exact readings first, but retain single-character mistakes for verification.
    // OCR often reads the blue EU strip as extra letters ("PL", "AL") in front of the plate: keep that region.
    if (expected.length >= 5 && text.length > expected.length && text.includes(expected)) return 1 + region.confidence
    if (expected && text !== expected) {
        const [short,long] = text.length <= expected.length ? [text,expected] : [expected,text]
        if (long.length - short.length > 1) return -1
        let i = 0
        while (i < short.length && short[i] === long[i]) i++
        if (short.slice(i + Number(short.length === long.length)) !== long.slice(i+1)) return -1
    }
    if (!expected && !/^[A-Z]{2,3}[0-9][A-Z0-9]{3,4}$/.test(text)) return -1
    return (text === expected ? 2 : 0) + region.confidence
}

function drawCrop(canvas,img,rect) {
    const w = img.naturalWidth, h = img.naturalHeight
    canvas.width = Math.max(1,Math.round(w * rect.width))
    canvas.height = Math.max(1,Math.round(h * rect.height))
    canvas.getContext('2d').drawImage(img,rect.x*w,rect.y*h,rect.width*w,rect.height*h,
        0,0,canvas.width,canvas.height)
}

function chooseCrop(images,onPick) {
    const dialog = add(document.body,'dialog')
    dialog.className = 'crop-dialog'
    dialog.setAttribute('aria-label','Zaznacz tablicę')
    const bar = add(dialog,'div')
    const photo = add(bar,'select')
    photo.setAttribute('aria-label','Zdjęcie źródłowe')
    images.forEach((img,i) => add(photo,'option','Zdjęcie '+(i+1)).value = i)
    add(bar,'button','Anuluj').onclick = () => dialog.close()
    add(dialog,'p','Przeciągnij od jednego rogu tablicy do przeciwległego.')
    const canvas = add(dialog,'canvas')
    const ctx = canvas.getContext('2d')
    let start
    const paint = () => ctx.drawImage(images[photo.selectedIndex],0,0,canvas.width,canvas.height)
    photo.onchange = async () => {
        start = null
        const img = images[photo.selectedIndex]
        await img.decode()
        const scale = Math.min(1,2000/Math.max(img.naturalWidth,img.naturalHeight))
        canvas.width = Math.round(img.naturalWidth*scale)
        canvas.height = Math.round(img.naturalHeight*scale)
        paint()
    }
    function point(e) {
        const b = canvas.getBoundingClientRect()
        const clamp = n => Math.min(1,Math.max(0,n))
        return {x:clamp((e.clientX-b.left)/b.width),y:clamp((e.clientY-b.top)/b.height)}
    }
    canvas.onpointerdown = e => {
        canvas.setPointerCapture(e.pointerId)
        start = point(e)
    }
    canvas.onpointermove = e => {
        if (!start) return
        const end = point(e)
        paint()
        ctx.strokeStyle = '#00ffbd'
        ctx.lineWidth = 3 * canvas.width / canvas.clientWidth
        ctx.strokeRect(start.x*canvas.width,start.y*canvas.height,
            (end.x-start.x)*canvas.width,(end.y-start.y)*canvas.height)
    }
    canvas.onpointercancel = () => {start=null; paint()}
    canvas.onpointerup = e => {
        if (!start) return
        const end = point(e)
        const rect = {x:Math.min(start.x,end.x),y:Math.min(start.y,end.y),
            width:Math.abs(end.x-start.x),height:Math.abs(end.y-start.y)}
        start = null
        if (rect.width*canvas.width < 12 || rect.height*canvas.height < 6) return paint()
        onPick(photo.selectedIndex,rect)
        dialog.close()
    }
    dialog.onclose = () => dialog.remove()
    dialog.showModal()
    photo.onchange()
}

function platePreview(fields,plate,row,gallery) {
    const images = [...gallery.querySelectorAll('img')]
    const section = add(fields,'section')
    section.className = 'plate-review'
    section.setAttribute('aria-label','Weryfikacja rejestracji')
    const canvas = add(section,'canvas')
    canvas.setAttribute('aria-label','Zbliżenie tablicy rejestracyjnej ze zdjęcia')
    const bar = add(section,'div')
    const caption = add(bar,'small','Szukam tablicy na zdjęciach…')
    caption.setAttribute('role','status')
    const next = add(bar,'button','Inne ujęcie')
    next.hidden = true
    const manual = add(bar,'button','Zaznacz tablicę')
    const recognize = add(bar,'button','Rozpoznaj zaznaczoną tablicę')
    recognize.type = 'button'
    recognize.hidden = true
    section.append(plate.parentElement)
    plate.maxLength = 16
    plate.autocomplete = 'off'
    plate.spellcheck = false
    const hits = []
    let current = 0, crop
    let inputVersion = 0
    plate.addEventListener('input',() => inputVersion++)
    function display(index,rect) {
        drawCrop(canvas,images[index],rect)
        caption.textContent = 'Zdjęcie '+(index+1)+' · '+row.photos[index].date.slice(11)
    }
    manual.onclick = () => chooseCrop(images,(index,rect) => {
        crop = {asset:row.photos[index].asset,...rect}
        recognize.hidden = false
        recognize.disabled = false
        next.hidden = true
        display(index,rect)
    })
    recognize.onclick = async () => {
        const selection = crop
        const version = inputVersion
        const initial = plate.value
        recognize.disabled = true
        caption.textContent = 'Rozpoznaję zaznaczoną tablicę…'
        try {
            const response = await fetch('/queue/'+row.id+'/recognize-plate-crop',{
                method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(selection)
            })
            if (!response.ok) throw Error()
            const result = await response.json()
            if (crop !== selection) return
            if (!result.plate) {
                caption.textContent = 'Nie rozpoznano numeru. Popraw zaznaczenie lub wpisz go ręcznie.'
            } else if (inputVersion !== version || plate.value !== initial) {
                caption.textContent = 'Odczyt: '+formatPlate(result.plate)+' · Twoja edycja pola została zachowana.'
            } else {
                plate.value = formatPlate(result.plate)
                plate.dispatchEvent(new Event('input',{bubbles:true}))
                caption.textContent = 'Odczytano numer. Sprawdź go przed zatwierdzeniem.'
            }
        } catch {
            if (crop === selection) caption.textContent = 'Rozpoznawanie nie powiodło się. Spróbuj ponownie.'
        } finally {
            if (crop === selection) recognize.disabled = false
        }
    }
    next.onclick = () => {
        current = (current+1) % hits.length
        display(hits[current].index,plateBox(hits[current]))
    }
    async function findPlate() {
        const expected = row.plate.toUpperCase().replace(/[^A-Z0-9]/g,'')
        for (const [index,p] of row.photos.entries()) {
            if (crop || !section.isConnected) return
            try {
                const res = await fetch('/plate-regions?asset='+encodeURIComponent(p.asset))
                if (!res.ok) continue
                const regions = await res.json()
                await images[index].decode()
                for (const r of regions) {
                    const score = plateScore(r,expected)
                    if (score >= 0) hits.push({...r,index,score,pixels:r.width*images[index].naturalWidth})
                }
            } catch { /* Continue with the remaining photos and allow manual selection. */ }
        }
        if (crop) return
        if (!hits.length) {
            caption.textContent = 'Brak automatycznego zbliżenia.'
            return
        }
        hits.sort((a,b) => b.score-a.score || b.pixels-a.pixels)
        next.hidden = hits.length < 2
        display(hits[0].index,plateBox(hits[0]))
    }
    const observer = new IntersectionObserver(entries => {
        if (entries.some(e => e.isIntersecting)) {
            observer.disconnect()
            findPlate()
        }
    },{rootMargin:'250px'})
    observer.observe(section)
}
