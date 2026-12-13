// JavaScript for Automation. Read only the named album, export only missing assets.
function run([album, id, directory]) {
    const photos = Application("Photos")
    const matches = photos.albums.whose({name: album})()
    if (matches.length !== 1) throw Error("Missing or ambiguous Photos album")
    const items = matches[0].mediaItems
    if (!id) {
        const ids = items.id(), dates = items.date()
        if (ids.length !== dates.length || JSON.stringify(ids) !== JSON.stringify(items.id())) throw Error("Album changed during scan")
        return JSON.stringify(ids.map((asset, i) => ({asset, taken: dates[i]?.toISOString()})))
    }
    const item = items.byId(id)
    if (item.id() !== id) throw Error("Missing asset")
    photos.export([item], {to: Path(directory), usingOriginals: false})
}
