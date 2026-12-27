function reviewErrors({photos,brand,plate,hours,bay,needsBuilding,description}) {
    const errors = {}
    if (!photos.length) errors.photos = 'Zaznacz co najmniej jedno zdjęcie.'
    else if (photos.length > 5) errors.photos = 'Zaznacz maksymalnie 5 zdjęć. Teraz wybrano '+photos.length+'.'
    else if (new Set(photos.map(p=>p.date.slice(0,10))).size > 1)
        errors.photos = 'Wybierz zdjęcia z jednego dnia.'
    else if (photos.some(p=>p.oversized)) errors.photos = 'Odznacz zdjęcia większe niż 200 MB.'
    if (!brand.trim()) errors.brand = 'Wpisz markę pojazdu.'
    if (!plate.trim()) errors.plate = 'Wpisz numer rejestracyjny.'
    else if (!/[\p{L}\p{N}]/u.test(plate)) errors.plate = 'Numer rejestracyjny musi zawierać litery lub cyfry.'
    if (!hours.trim()) errors.hours = 'Wpisz godzinę lub zakres godzin parkowania.'
    else if (hours.length > 60) errors.hours = 'Skróć zapis godziny do 60 znaków.'
    if (!bay) errors.bay = needsBuilding
        ? 'Dla zatoki 1 wybierz numer budynku 31 lub 33.'
        : 'Wybierz zatokę na mapie lub z listy.'
    if (description !== undefined && !description.trim()) errors.description = 'Wpisz opis zgłoszenia.'
    return errors
}

function showFieldError(input, message, id, container = input.parentElement) {
    const existing = document.getElementById(id)
    if (!message) {
        existing?.remove()
        input.removeAttribute('aria-invalid')
        input.removeAttribute('aria-describedby')
        return
    }
    const error = existing || document.createElement('span')
    if (!existing) {
        error.id = id
        error.className = 'field-error'
        error.setAttribute('role','alert')
        container.append(error)
    }
    if (error.textContent !== message) error.textContent = message
    input.setAttribute('aria-invalid','true')
    input.setAttribute('aria-describedby',id)
}

function validateReview({id,fields,gallery,selected,buildingChoice,customLocation = () => false}) {
    let attempted = false
    function validate(focus = false) {
        if (!focus && !attempted) return
        attempted = true
        const {brand,plate,hours,bay,description} = fields
        const errors = reviewErrors({photos:selected(),brand:brand.value,plate:plate.value,
            hours:hours.value,description:description?.value,bay:customLocation() || bay.value,needsBuilding:!buildingChoice.hidden})
        for (const [name,input] of Object.entries(fields)) {
            showFieldError(input,errors[name],'error-'+id+'-'+name,name==='photos' ? gallery : input.parentElement)
        }
        const first = Object.keys(errors)[0]
        if (focus && first) {
            const target = fields[first]
            target.focus({preventScroll:true})
            target.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'})
        }
        return !first
    }
    for (const input of [fields.brand,fields.plate,fields.hours,fields.description].filter(Boolean)) {
        input.addEventListener('input',()=>validate())
    }
    fields.bay.addEventListener('change',()=>validate())
    gallery.addEventListener('change',()=>validate())
    return () => validate(true)
}
