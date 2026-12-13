// JavaScript for Automation. Read only the named album, export only missing assets.
function run([album, id, directory]) {
    const photos = Application("Photos")
    const matches = photos.albums.whose({name: album})()
    if (matches.length !== 1) throw Error("Missing or ambiguous Photos album")
    const items = matches[0].mediaItems
    if (!id || id === "--gps") {
        const ids = items.id(), dates = items.date()
        if (ids.length !== dates.length || JSON.stringify(ids) !== JSON.stringify(items.id())) throw Error("Album changed during scan")
        let locations
        if (id === "--gps") {
            try { locations = items.location() } catch (_) {}
        }
        const rows = ids.map((asset, i) => {
            const row = {asset, taken: dates[i]?.toISOString()}
            if (id !== "--gps") return row
            let point = locations?.length === ids.length ? locations[i] : null
            if (!Array.isArray(point)) {
                try { point = items.byId(asset).location() } catch (_) {}
            }
            if (Array.isArray(point) && point.length === 2 && point.every(Number.isFinite)) {
                const [lat, lon] = point
                if (Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && (lat || lon)) row.gps = {lat,lon}
            }
            return row
        })
        if (JSON.stringify(ids) !== JSON.stringify(items.id())) throw Error("Album changed during GPS scan")
        return JSON.stringify(rows)
    }
    const item = items.byId(id)
    if (item.id() !== id) throw Error("Missing asset")
    photos.export([item], {to: Path(directory), usingOriginals: false})
}
