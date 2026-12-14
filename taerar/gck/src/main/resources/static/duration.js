function polishPlural(n, one, few, many) {
    if (n === 1) return one
    return n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many
}

/** "za 2 dni i 3 godziny": at most the two largest non-zero units, rounded up to a minute. */
function relativeDuration(milliseconds) {
    const minutes = Math.ceil(milliseconds / 60000)
    if (minutes <= 0) return 'za mniej niż minutę'
    const parts = [
        [Math.floor(minutes / 1440), 'dzień', 'dni', 'dni'],
        [Math.floor(minutes / 60) % 24, 'godzinę', 'godziny', 'godzin'],
        [minutes % 60, 'minutę', 'minuty', 'minut']
    ].filter(([n]) => n > 0).slice(0, 2)
        .map(([n, one, few, many]) => n + ' ' + polishPlural(n, one, few, many))
    return 'za ' + parts.join(' i ')
}
