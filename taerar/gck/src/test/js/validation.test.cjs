const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const nodes = new Map()
const actions = []
function input(value) {
    return {
        value, attrs:{}, listeners:{},
        parentElement:{append:node=>nodes.set(node.id,node)},
        setAttribute(k,v){this.attrs[k]=v},
        removeAttribute(k){delete this.attrs[k]},
        addEventListener(k,f){this.listeners[k]=f},
        focus(){actions.push(['focus',this])},
        scrollIntoView(options){actions.push(['scroll',this,options.block])},
        remove(){nodes.delete(this.id)}
    }
}
const context = {
    document:{getElementById:id=>nodes.get(id),createElement:()=>input('')},
    matchMedia:()=>({matches:false})
}
vm.runInNewContext(fs.readFileSync(__dirname+'/../../main/resources/static/validation.js','utf8'),context)
const {reviewErrors,validateReview} = context
const photo = {date:'01.01.2026 10:00:00'}
const valid = {photos:[photo],brand:'Opel',plate:'GD12345',hours:'10:00',bay:'0'}

test('missing fields, ambiguous building and attachment limits',()=>{
    assert.deepEqual(Object.keys(reviewErrors(valid)),[])
    assert.deepEqual(Object.keys(reviewErrors({...valid,brand:' ',plate:'---',hours:'',bay:'',photos:[]})),
        ['photos','brand','plate','hours','bay'])
    assert.match(reviewErrors({...valid,bay:'',needsBuilding:true}).bay,/31 lub 33/)
    assert.match(reviewErrors({...valid,photos:Array(6).fill(photo)}).photos,/maksymalnie 5/)
    assert.match(reviewErrors({...valid,photos:[photo,{date:'02.01.2026 10:00:00'}]}).photos,/jednego dnia/)
    assert.match(reviewErrors({...valid,photos:[{...photo,oversized:true}]}).photos,/200 MB/)
})

test('focus and scroll to missing bay, clear errors on correction without stealing focus',()=>{
    const fields = Object.fromEntries(Object.entries(valid).map(([k,v])=>[k,input(v)]))
    fields.bay.value=''
    const buildingChoice={hidden:true}
    const validate = validateReview({fields,id:2,gallery:input(''),selected:()=>[photo],buildingChoice})
    assert.equal(validate(),false)
    assert.deepEqual(actions,[['focus',fields.bay],['scroll',fields.bay,'center']])
    assert.equal(fields.bay.attrs['aria-invalid'],'true')
    assert.match(nodes.get('error-2-bay').textContent,/Wybierz zatokę/)
    buildingChoice.hidden=false
    fields.bay.listeners.change()
    assert.match(nodes.get('error-2-bay').textContent,/31 lub 33/)
    fields.bay.value='0'
    fields.bay.listeners.change()
    assert.equal(nodes.size,0)
    assert.equal(fields.bay.attrs['aria-invalid'],undefined)
    assert.equal(validate(),true)
    assert.equal(actions.length,2)
    fields.brand.value=''
    fields.plate.value=''
    assert.equal(validate(),false)
    assert.equal(actions[2][1],fields.brand)
    assert.equal(fields.plate.attrs['aria-invalid'],'true')
})
