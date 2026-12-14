const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
// overview.js touches the DOM only when `document` exists, so it loads as plain functions here.
const script = fs.readFileSync(__dirname+'/../../main/resources/static/overview.js','utf8')
const {brandKind,matchesBrand,matchesStatus} = vm.runInNewContext(script+'\n({brandKind,matchesBrand,matchesStatus})')

test('brand kind separates missing, manual and automatic brands',()=>{
    assert.equal(brandKind({brand:'',brandSource:'AUTO'}),'EMPTY')
    assert.equal(brandKind({brand:'',brandSource:'MANUAL'}),'EMPTY')
    assert.equal(brandKind({brand:'Opel',brandSource:'MANUAL'}),'MANUAL')
    assert.equal(brandKind({brand:'Opel',brandSource:'AUTO'}),'AUTO')
    assert.equal(brandKind({brand:'Opel'}),'AUTO')
})

test('brand filter matches one kind or everything',()=>{
    assert.ok(matchesBrand('','AUTO'))
    assert.ok(matchesBrand('MANUAL','MANUAL'))
    assert.ok(!matchesBrand('MANUAL','AUTO'))
    assert.ok(!matchesBrand('EMPTY','AUTO'))
})

test('temporarily hidden cases appear only under their own filter',()=>{
    assert.ok(matchesStatus('','REVIEW',false))
    assert.ok(!matchesStatus('','REVIEW',true))
    assert.ok(!matchesStatus('REVIEW','REVIEW',true))
    assert.ok(matchesStatus('HIDDEN','REVIEW',true))
    assert.ok(!matchesStatus('HIDDEN','REVIEW',false))
})
