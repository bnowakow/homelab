const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const script = fs.readFileSync(__dirname+'/../../../mac/photos.js','utf8')

function scan(points,bulk=true) {
    const ids = points.map((_,i)=>String(i))
    const mediaItems = {id:()=>ids,date:()=>ids.map(()=>new Date(0)),
        location:()=>{if (!bulk) throw Error(); return points},
        byId:id=>({location:()=>points[id]})}
    const Application = ()=>({albums:{whose:()=>()=>[{mediaItems}]}})
    return JSON.parse(vm.runInNewContext(script+'\nrun(["sample","--gps"])',{Application}))
}
test('Photos GPS preserves latitude, longitude and asset alignment',()=>{
    for (const bulk of [true,false]) {
        const rows = scan([null,[54.4,18.55],[null,18],[0,0],[100,190]],bulk)
        assert.deepEqual(rows[1].gps,{lat:54.4,lon:18.55})
        assert.equal(rows[1].asset,'1')
        assert.equal(rows.filter(row=>row.gps).length,1)
    }
})
