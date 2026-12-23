const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),cp=require('node:child_process'),path=require('node:path');
const {additiveApp,restoreHistoryApp,singleHistoryBase}=require('../../tools/audit-edit-api.cjs');
const root=path.resolve(__dirname,'../..'),source=fs.readFileSync(path.join(root,'assets/app/js/app.js'),'utf8');
const baseline=cp.execFileSync('git',['show','c37bb07e30c711025da325a14bbbb4a8345d06d7:assets/app/js/app.js'],{cwd:root,encoding:'utf8',maxBuffer:8*1024*1024});
const contract=JSON.parse(fs.readFileSync(path.join(root,'tests/baselines/edit-api.json')));
test('Edit API changes require the exact owners and both function fingerprints',()=>{
 const {audit: verify}=require('../../tools/audit-edit-api.cjs');
 function reject(change, message) {
  const candidate=structuredClone(contract);
  change(candidate.editApiChanges);
  assert.throws(()=>verify(root,candidate), message);
 }
 for(const side of ['after','before']) {
  reject(entries=>{entries.editApiShape[side]='0'.repeat(64)},new RegExp('editApiShape '+side+' Edit API fingerprint'));
 }
 reject(entries=>{entries.editApiVector=entries.editApiShape},/Exact authorized Edit API changes/);
 reject(entries=>{delete entries.editApiShape},/Exact authorized Edit API changes/);
});
const beforeHistory=cp.execFileSync('git',['show',singleHistoryBase+':assets/app/js/app.js'],{cwd:root,encoding:'utf8',maxBuffer:8*1024*1024});
const audit=(s,productChanges=contract.productChanges||{},removals=contract.legacyStatementRemovals,
 moves=contract.legacyStatementMoves)=>additiveApp(restoreHistoryApp(s,beforeHistory,contract.singleHistoryChanges['app.js'].functions),baseline,contract.testing.changes,productChanges,removals,moves);
test('risk batch preserves app statements except separately fingerprinted product repairs',()=>{
 const result=audit(source);assert.equal(result.wrappers,2);assert.equal(result.retirements,0);assert.equal(result.testingChanges.length,4);assert(result.testingMembers>40&&result.legacyStatements>1000);
 const actual={before:result.legacyStatementsBeforeRemovals,after:result.legacyStatements,removed:result.legacyStatementRemovals};
 const declaredDeletions=Object.values(contract.productChanges).filter(change=>change.after===null).length;
 const expected={before:2502,after:2496-declaredDeletions,removed:[
  "bind('down', 'global', 'a', () => {\n    window.__showAxes__ = !window.__showAxes__;\n    if (toggleAxes) toggleAxes.checked = !!window.__showAxes__;\n    syncAllAppearanceActionToggleButtons();\n    scheduleAppearancePresetAutosave();\n  });",
  "bind('down', 'global', 'b', () => batchBtn && batchBtn.click());",
  "bind('down', 'global', 'i', () => {\n    toggleActiveSurfaceVisibility();\n  });",
  "bind('down', 'global', 's', () => saveBtn && saveBtn.click());",
  "bind('down', MODES.MEASURE, 'v', () => { toggleExclusiveDisplayWindow(NON_EDIT_WINDOW_ID.VIEW_PANEL); });",
  "let __lastBondUpdate = 0;",
 ]};
 console.log(JSON.stringify({actual,expected}));
 assert.deepEqual(actual,expected);
});
test('the authorized removal does not permit another legacy statement to disappear',()=>{
 const statement='const BOHR_TO_ANG = 0.529177210903;';
 const changed=source.replace(statement,'');assert.notEqual(changed,source);
 let actual='accepted';
 try { audit(changed); } catch(error) { actual=error.message.split('\n',1)[0]; }
 const expected='Existing app statements changed beyond the opt-in hydrogen extensions';
 console.log(JSON.stringify({unlistedRemoval:statement,actual,expected}));
 assert.equal(actual,expected);
});
test('the removal allowance requires the exact key set and baseline fingerprint',()=>{
 const removals=contract.legacyStatementRemovals;
 assert.throws(()=>audit(source,undefined,{}),/Exactly the six authorized legacy statement removals/);
 assert.throws(()=>audit(source,undefined,{...removals,'const BOHR_TO_ANG = 0.529177210903;':'0'.repeat(64)}),
  /Exactly the six authorized legacy statement removals/);
 assert.throws(()=>audit(source,undefined,{...removals,'let __lastBondUpdate = 0;':'0'.repeat(64)}),
  /Original legacy statement fingerprint/);
});
test('the three-pixel connection repair cannot drift past its declared fingerprint',()=>{
 const changed=source.replace('lineWidth: { value: 3 }','lineWidth: { value: 4 }');assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/changed product fingerprint/);
});
test('an approved product repair must match its original source fingerprint too',()=>{
 const changes=structuredClone(contract.productChanges);changes.updateEditSelectionVisuals.before='0'.repeat(64);
 assert.throws(()=>audit(source,changes),/original product fingerprint/);
});
test('the View shortcut replacement must match both statement fingerprints',()=>{
 const changed=source.replace('if (!e.altKey) setMode(MODES.DISPLAY);','if (!e.altKey) setMode(MODES.MEASURE);');
 assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/Every declared product change must be checked/);
 const changes=structuredClone(contract.productChanges);changes['statement:bindViewMode'].before='0'.repeat(64);
 assert.throws(()=>audit(source,changes),/statement:bindViewMode original product fingerprint/);
});
test('a Testing getter conversion cannot masquerade as an additive API',()=>{
 const changed=source.replace('return Array.isArray(selection) ? selection.slice() : [];','return [];');assert.notEqual(changed,source);assert.throws(()=>audit(changed),/Testing object changed/);
});
test('an unrelated legacy product change is rejected',()=>{
 const changed=source.replace("window.addEventListener('keydown', handleApplicationEscape, true);","window.addEventListener('keydown', handleApplicationEscape, false);");assert.notEqual(changed,source);assert.throws(()=>audit(changed),/Existing app statements changed/);
});
test('a fingerprint cannot authorize an unlisted new product function',()=>{
 const name='step3bUnlistedHelper';
 const declaration=`function ${name}() { return true; }`;
 const anchor='const BOHR_TO_ANG = 0.529177210903;';
 const changed=source.replace(anchor,`${anchor}\n  ${declaration}`);
 assert.notEqual(changed,source);
 const after=require('node:crypto').createHash('sha256').update(declaration).digest('hex');
 const changes={...contract.productChanges,[name]:{
  before:null,after,reason:'Attempt to authorize an unlisted function.',units:[],
 }};
 assert.throws(()=>audit(changed,changes),/Only the enumerated private product statements may be added/);
});
test('a newly mutable API binding is rejected',()=>{
 const changed=source.replace('const editApiReadSystem','let editApiReadSystem');assert.notEqual(changed,source);assert.throws(()=>audit(changed),/module let/);
});
test('a mutable orbital product API binding is rejected',()=>{
 const changed=source.replace('const orbitalProductApi','let orbitalProductApi');assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/module let/);
});
test('the orbital exposure cannot publish an extra method',()=>{
 const changed=source.replace('snapshot:orbitalProductApi.snapshot});','snapshot:orbitalProductApi.snapshot,extra:orbitalProductApi.list});');
 assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/Exact VibeMolOrbitals exposure/);
});
test('Track A exposures reject a single altered character and Reset is assigned once',()=>{
 for(const [ns,member] of [['VibeMolOrbitals','setPose'],['VibeMolResults','resetVibration'],['VibeMolScenes','activate']]) {
  const start=source.indexOf('window.'+ns);
  const index=source.indexOf(member,source.indexOf('window.'+ns+(ns==='VibeMolScenes'?' =':'='),start));
  assert(index>start);
  const changed=source.slice(0,index)+'X'+source.slice(index+1);
  assert.throws(()=>audit(changed),error=>{
   console.log(ns,error.message.split('\n')[0]);
   return error.message.includes('Exact '+ns+' exposure');
  });
 }
 const reset='viewReset.onclick = resetFocusedView;';
 const twice=source.replace(reset,reset+'\n  '+reset);
 assert.notEqual(twice,source);
 assert.throws(()=>audit(twice),error=>{
  console.log('Second assignment',error.message.split('\n')[0]);
  return error.message.includes('Exactly one viewReset.onclick assignment');
 });
});
test('a mutable vector product API binding is rejected',()=>{
 const changed=source.replace('const vectorProductApi','let vectorProductApi');assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/module let/);
});
test('the vector exposure cannot publish an extra method',()=>{
 const changed=source.replace('clear:vectorProductApi.clear});','clear:vectorProductApi.clear,extra:vectorProductApi.list});');
 assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/Exact VibeMolVectors exposure/);
});
test('an authorized member cannot change past its declared fingerprint',()=>{
 const changed=source.replace("callEditApiTesting('selection', indices)","callEditApiTesting('selection', [])");assert.notEqual(changed,source);assert.throws(()=>audit(changed),/changed fingerprint/);
});
test('an omitted declared change cannot silently shrink the batch guard',()=>{
 const changes={...contract.testing.changes};delete changes.projectHaloGhostToClient;
 assert.throws(()=>additiveApp(source,baseline,changes,contract.productChanges,contract.legacyStatementRemovals),/Exactly the four/);
});
test('the lazy facade fails before reading a record when the product API is absent',()=>{
 const parser=require(path.join(process.env.VIBEMOL_BABEL_ROOT,'parser')),vm=require('node:vm');
 const node=parser.parse(source).program.body[0].expression.callee.body.body.find(n=>n.type==='FunctionDeclaration'&&n.id.name==='editApiTestingSnapshot');
 const run=vm.runInNewContext('('+source.slice(node.start,node.end)+')',{window:{},editApiFault:code=>{throw Object.assign(new Error(code),{code});}});
 assert.throws(()=>run(),error=>error.code==='API_NOT_READY');
});
test('the projection query rejects an occupied identity and never coerces a request',()=>{
 const {surface}=require('../../tools/audit-edit-api.cjs'),vm=require('node:vm');
 const member=surface(source).testingMembers.projectHaloGhostToClient;
 const query=vm.runInNewContext('({'+member+'}).projectHaloGhostToClient',{
  editHaloController:null,editHaloUiState:{visible:true,ghosts:[{index:1,world:{x:1,y:2,z:3}}]},
  THREE:{Vector3:class{constructor(x,y,z){Object.assign(this,{x,y,z});}}},projectWorldToClient:()=>({x:10,y:20,visible:true})});
 for(const request of [0,'1',1.5,-1,NaN])assert.equal(query(request),null);
 assert.deepEqual(JSON.parse(JSON.stringify(query(1))),{index:1,x:10,y:20,visible:true});
});
test('native-suite error collectors receive rejection comparands and serialization cannot swallow the original error',()=>{
 const parser=require(path.join(process.env.VIBEMOL_BABEL_ROOT,'parser')),vm=require('node:vm');
 const node=parser.parse(source).program.body[0].expression.callee.body.body.find(n=>n.type==='FunctionDeclaration'&&n.id.name==='callEditApiTesting');
 const records=[],error=Object.assign(new Error('ATOM_NOT_FOUND'),{editApi:{code:'ATOM_NOT_FOUND',details:{actual:999,expected:[0,1]}}});
 const run=vm.runInNewContext('('+source.slice(node.start,node.end)+')',{editApiTestingSetSelection:()=>{throw error;},console:{error:line=>records.push(line)}});
 assert.throws(()=>run('selection',[0,999]),caught=>caught===error);
 const receipt=JSON.parse(records.pop().slice('[edit-testing-rejection] '.length));
 assert.deepEqual(receipt,{operation:'selection',requested:[[0,999]],error:error.editApi});
 const cyclic=[];cyclic.push(cyclic);assert.throws(()=>run('selection',cyclic),caught=>caught===error);
 assert.equal(JSON.parse(records.pop().slice('[edit-testing-rejection] '.length)).requested,'non-JSON request');
});

test('only the declared CAS default is normalized and other settings still fail the legacy freeze',()=>{
 const {restoreDeclaredModelDefaults}=require('../../tools/audit-edit-api.cjs');
 const previous="(function(){const defaults=Object.freeze({method:'cumulative',sigma:.98});})();";
 const source="(function(){const defaults=Object.freeze({method:'cas',sigma:.98});})();";
 const changes=[{key:'method',before:'cumulative',after:'cas',reason:'Human-authorized CAS default'}];
 const semantic=code=>JSON.stringify(require(path.join(process.env.VIBEMOL_BABEL_ROOT,'parser')).parse(code),
  (key,value)=>['start','end','loc','extra'].includes(key)?undefined:value);
 assert.equal(semantic(restoreDeclaredModelDefaults(source,previous,changes)),semantic(previous));
 assert.throws(()=>restoreDeclaredModelDefaults(source.replace("method:'cas'","method:'total'"),previous,changes),/Declared model default/);
 assert.throws(()=>restoreDeclaredModelDefaults(source,previous,[{...changes[0],before:'cutoff'}]),/Original model default/);
 assert.notEqual(semantic(restoreDeclaredModelDefaults(source.replace('sigma:.98','sigma:.97'),previous,changes)),semantic(previous));
 assert.notEqual(semantic(restoreDeclaredModelDefaults(source,previous,[])),semantic(previous));
});

test('record mode updates exactly one authorized function and preserves the reason verbatim',()=>{
 const {recordProductChanges}=require('../../tools/audit-edit-api.cjs');
 const name='applyVectorProductState';
 const line='window.VibeMolVectorsModel.restore(record.vol, afterVectors);';
 const changed=source.replace(line,line+' // record-mode control');
 assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/changed product fingerprint/);
 const reason='Authorized recording text. ';
 const result=recordProductChanges(root,changed,contract,contract,[name],reason);
 assert.notEqual(result.productChanges[name].after,contract.productChanges[name].after);
 assert.equal(result.productChanges[name].reason,reason);
 assert.equal(result.productChanges[name].before,contract.productChanges[name].before);
 const restored=structuredClone(result);
 restored.productChanges[name]=contract.productChanges[name];
 assert.deepEqual(restored,contract);
 audit(changed,result.productChanges);
});
test('Track A recording continues all three historical statements and appends its reason only once',()=>{
 const {recordProductChanges}=require('../../tools/audit-edit-api.cjs');
 const previous=JSON.parse(cp.execFileSync('git',['show','c0eafc9e1e8910cca16b7ff94f790e3deca80d34:tests/baselines/edit-api.json'],{cwd:root}));
 const targets=['statement:fileLoadInlineErrors','statement:figureViewportScale','statement:property:viewReset.onclick'];
 const reason='Expose the twelve authorized 0.10.32 Track A commands through shared scene, camera, appearance, Figure, load, session, grid and vibration operations.';
 const recorded=recordProductChanges(root,source,previous,previous,targets,reason);
 const repeated=recordProductChanges(root,source,recorded,recorded,targets,reason);
 for(const key of ['statement:fileLoadInlineErrors','statement:figureViewportScale','statement:viewReset']) {
  const prior=previous.productChanges[key],entry=recorded.productChanges[key];
  assert.equal(entry.before,prior.before,key);
  assert.equal(entry.reason,prior.reason+' '+reason,key);
  assert.deepEqual(repeated.productChanges[key],entry,key);
  assert.deepEqual(contract.productChanges[key],entry,key);
 }
 assert(!Object.hasOwn(recorded.productChanges,'statement:property:viewReset.onclick'));
});
test('record mode rejects edits to baseCommit or original fingerprints',()=>{
 const {recordProductChanges}=require('../../tools/audit-edit-api.cjs');
 const name='applyVectorProductState';
 const altered=structuredClone(contract);
 altered.productChanges[name].before='0'.repeat(64);
 assert.throws(()=>recordProductChanges(root,source,altered,contract,[name],'approved'),/original fingerprint/);
 altered.productChanges[name].before=contract.productChanges[name].before;
 altered.baseCommit='0'.repeat(40);
 assert.throws(()=>recordProductChanges(root,source,altered,contract,[name],'approved'),/baseCommit/);
 assert.throws(()=>recordProductChanges(root,source,contract,contract,['unlistedFunction'],'approved'),/original target must resolve/);
 const statement='statement:let:measurementLayoutKey';
 const typed=structuredClone(contract);
 typed.productChanges[statement]={before:'0'.repeat(64),after:null,reason:'approved',units:[]};
 assert.throws(()=>recordProductChanges(root,source,typed,contract,[statement],'approved'),/original fingerprint differs from baseCommit/);
});
test('record mode keeps the existing units and measures only explicitly added helpers',()=>{
 const {recordProductChanges}=require('../../tools/audit-edit-api.cjs');
 const name='setMode', unit='cameraAuditControl';
 const anchor='function setMode(newMode, options = {}) {';
 const changed=source.replace(anchor,anchor+'\n    function '+unit+'() { return currentMode; }');
 assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/changed product fingerprint/);
 const recorded=recordProductChanges(root,changed,contract,contract,[name],'approved');
 assert.deepEqual(recorded.productChanges[name].units,contract.productChanges[name].units);
 audit(changed,recorded.productChanges);
 const withHelper=recordProductChanges(root,changed,contract,contract,[name],'approved',{units:{[name]:[unit]}});
 assert.deepEqual(withHelper.productChanges[name].units,[{file:'app.js',name:unit,count:1,inputs:['currentMode']}]);
 const locals=Array.from({length:15},(_,i)=>'dependency'+i);
 const synthetic='(()=>{const '+locals.map(local=>local+'=1').join(',')+';\nfunction '+name+'(){}\nfunction '+unit+
  '(){return ['+locals.join(',')+'];}})();';
 assert.throws(()=>recordProductChanges(root,synthetic,contract,contract,[name],'approved',{units:{[name]:[unit]}}),/fewer than 15/);
});
test('record mode derives a new statement fingerprint from the verified base',()=>{
 const {recordProductChanges}=require('../../tools/audit-edit-api.cjs');
 const name='statement:let:measurementLayoutKey';
 const edited=source.replace("let measurementLayoutKey = '';","let measurementLayoutKey = 'fixture';");
 assert.notEqual(edited,source);
 assert.throws(()=>audit(edited),/Existing app statements changed/);
 const result=recordProductChanges(root,edited,contract,contract,[name],'approved');
 assert.notEqual(result.productChanges[name].before,result.productChanges[name].after);
 assert.deepEqual(result.productChanges[name].units,[]);
 audit(edited,result.productChanges);
});
test('recorded deletions require the entire binding and every reference to be gone',()=>{
 const {recordProductChanges}=require('../../tools/audit-edit-api.cjs');
 const deletions=['restoreMeasurementSurfaceView','statement:measurementViewBeforeFit'];
 const result=recordProductChanges(root,'(()=>{})();',contract,contract,[],'approved',{deletions});
 const anchor='const BOHR_TO_ANG = 0.529177210903;';
 const parser=require(path.join(process.env.VIBEMOL_BABEL_ROOT,'parser'));
 const statements=parser.parse(source).program.body[0].expression.callee.body.body;
 for(const name of deletions) {
  const entry=result.productChanges[name];
  assert.match(entry.before,/^[0-9a-f]{64}$/);
  assert.equal(entry.after,null);
  const changes={...contract.productChanges,[name]:entry};
  const binding=name.replace('statement:','');
  const isStatement=name.startsWith('statement:');
  const declaration=isStatement?'let '+binding+' = null;':'function '+binding+'() {}';
  const node=statements.find(statement=>isStatement
   ?statement.declarations?.some(item=>item.id.name===binding):statement.id?.name===binding);
  const without=node?source.slice(0,node.start)+source.slice(node.end):source;
  assert.throws(()=>audit(without.replace(anchor,anchor+'\n  '+declaration),changes),/still exists/);
  assert.throws(()=>audit(without.replace(anchor,anchor+'\n  void '+binding+';'),changes),/still referenced/);
 }
});

test('the declared adjacent vibration controller move passes',()=>{
 assert.deepEqual(audit(source).legacyStatementMoves,contract.legacyStatementMoves);
});

test('an undeclared legacy statement move is rejected',()=>{
 const first='const BOHR_TO_ANG = 0.529177210903;';
 const second='const getElementSymbol = z => window.VibeMolElementUtils.getElementSymbol(z, ATOM_Z_TO_DATA);';
 const pair=first+'\n  '+second;
 assert(source.includes(pair));
 const changed=source.replace(pair,second+'\n  '+first);
 assert.throws(()=>audit(changed),/Existing app statements changed/);
 assert.throws(()=>audit(source,undefined,undefined,[]),/Exactly one authorized legacy statement move/);
});

test('the declared moved statement must land immediately before its anchor',()=>{
 const parser=require(path.join(process.env.VIBEMOL_BABEL_ROOT,'parser'));
 const statements=parser.parse(source).program.body[0].expression.callee.body.body;
 const binding=name=>statements.find(n=>n.declarations?.some(d=>d.id.name===name));
 const moved=binding('vibrationRuntimeController'),anchor=binding('symmetryPanelController');
 assert(moved && anchor && moved.end<anchor.start);
 const changed=source.slice(0,moved.start)+source.slice(moved.end,anchor.end)
  +'\n  '+source.slice(moved.start,moved.end)+source.slice(anchor.end);
 assert.throws(()=>audit(changed),/Moved statement must immediately precede its declared anchor/);
});

test('the declared move cannot cover an undeclared edit',()=>{
 const changed=source.replace('    rebuildAppearanceMolecules,\n  });',
  '    rebuildAppearanceMolecules: () => {},\n  });');
 assert.notEqual(changed,source);
 assert.throws(()=>audit(changed),/Every declared product change must be checked/);
});

test('the move allowlist rejects a second declaration',()=>{
 const moves=[...contract.legacyStatementMoves,{...contract.legacyStatementMoves[0],reason:'Extra move.'}];
 assert.throws(()=>audit(source,undefined,undefined,moves),/Exactly one authorized legacy statement move/);
});

test('the shared history ledger checks the exact runtime recorder and cannot authorize other app statements',()=>{
 const authorized=contract.singleHistoryChanges['app.js'].functions;
 const changed=source.replace('return editState.pushHistoryCommand(entry);','return true;');
 assert.notEqual(changed,source);
 assert.throws(()=>restoreHistoryApp(changed,beforeHistory,authorized),/recordHistoryEntry changed history fingerprint/);
 assert.throws(()=>restoreHistoryApp(source,beforeHistory,{...authorized,vec3Equal:authorized.recordHistoryEntry}),
  /Exact shared-history app targets/);
});

test('the measurement and surface exposures have exactly their reviewed members',()=>{
 for (const ns of ['VibeMolMeasure','VibeMolSurfaces']) {
  const exposed='window.'+ns+' = Object.freeze({ list:';
  assert(source.includes(exposed));
  assert.throws(()=>audit(source.replace(exposed,exposed.replace('list:', 'other:'))),new RegExp('Exact '+ns+' exposure'));
 }
});
