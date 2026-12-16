const test = require('node:test')
const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const status = vm.runInNewContext(fs.readFileSync('src/main/resources/static/queue.js','utf8')+'\nqueueStatus')
test('queue distinguishes ready order, a pending draft and the GCK delay',()=>{
    const row = {state:'READY',position:1}
    assert.match(status(row),/kolejny cykl/)
    assert.doesNotMatch(status(row,{id:4,state:'DRAFT'}),/#4/)
    assert.match(status({...row,position:2}),/wcześniejsze/)
    assert.match(status({...row,blockedUntil:'12:00'},{id:4,state:'OPENING'}),/#4.*12:00/)
    assert.match(status({state:'REVIEW'}),/weryfikacji/)
    assert.match(status({state:'ERROR'}),/Błąd/)
})
