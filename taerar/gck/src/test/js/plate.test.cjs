const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const script = name => fs.readFileSync(__dirname+'/../../main/resources/static/'+name+'.js','utf8')
const context = {}
vm.runInNewContext(script('plate'), context)
const {plateScore, plateBox, drawCrop, formatPlate} = context

test('exact match before errors, retain a changed, missing or extra character', () => {
    const score = text => plateScore({text,confidence:0.9},'GD12345')
    for (const t of ['GD1234S','GD2345','GD123345']) {
        assert.ok(score(t) >= 0)
        assert.ok(score(t) < score('GD12345'))
    }
    assert.equal(score('GA88888'),-1)
    assert.equal(plateScore({text:'PARKING',confidence:1},''),-1)
})
test('plate margins stay within the original photo', () => {
    const r = plateBox({x:.01,y:.01,width:.98,height:.98})
    assert.equal(r.x,0)
    assert.equal(r.y,0)
    assert.equal(r.width,1)
    assert.equal(r.height,1)
})
test('source rectangle uses photo resolution, not thumbnail size or recognized string', () => {
    const img = {naturalWidth:4000,naturalHeight:3000,width:160,height:120}
    const canvas = {getContext:()=>({drawImage:(...args)=>{canvas.drawn=args}})}
    drawCrop(canvas,img,{x:.25,y:.75,width:.2,height:.05})
    assert.deepEqual(canvas.drawn,[img,1000,2250,800,150,0,0,800,150])
})
test('theme persists only the user preference and defaults to the system', () => {
    const select = {}
    const dataset = {}
    const localStorage = {getItem:k=>localStorage[k],setItem:(k,v)=>localStorage[k]=v}
    const document = {documentElement:{dataset},querySelector:()=>select,addEventListener:(_,init)=>init()}
    const load = ()=>vm.runInNewContext(script('theme'),{document,localStorage})
    load()
    assert.equal(dataset.theme,'system')
    for (const choice of ['dark','light','system']) {
        select.value = choice
        select.onchange()
        load()
        assert.equal(dataset.theme,choice)
    }
    assert.deepEqual(Object.keys(localStorage).filter(k=>k.startsWith('gck.')),['gck.theme'])
})

test('plate read together with the EU strip letters is still accepted', () => {
    assert.ok(plateScore({text:'ALGTC50180',confidence:0.3},'GTC50180') > 0)
    assert.equal(plateScore({text:'ALGTC5018099',confidence:0.3},'GD12345'),-1)
})

test('plate is shown with a space after the county prefix', () => {
    assert.equal(formatPlate('GTC50180'),'GTC 50180')
    assert.equal(formatPlate('gd1e273'),'GD 1E273')
    assert.equal(formatPlate('GTC 50180'),'GTC 50180')
    assert.equal(formatPlate(''),'')
    assert.equal(formatPlate('PARKING'),'PARKING')
})
