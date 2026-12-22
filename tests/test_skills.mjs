import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,writeFile,symlink,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {SkillCatalog, readSkillTool, skillCatalog} from '../src/runtime/skills.ts';
import {AgentRuntime} from '../src/agent/runtime.ts';
import {AgentStore} from '../src/agent/storage.ts';
import {randomUUID} from 'node:crypto';

test('skill discovery, namespace activation, explicit selection and reference boundaries',async t=>{
 const root=await mkdtemp(join(tmpdir(),'seudaily-skills-'));t.after(()=>rm(root,{recursive:true,force:true}));
 await mkdir(join(root,'audit','references'),{recursive:true});
 await writeFile(join(root,'audit','SKILL.md'),'---\nname: audit\ndescription: fixture\nnamespaces: [training-plan]\n---\nCHECKED_RULE');
 await writeFile(join(root,'audit','references','note.md'),'reference fact');
 const catalog=new SkillCatalog(root);
 assert.equal((await catalog.list())[0].name,'audit');
 assert.match((await catalog.instructions([],['training-plan'])).content,/CHECKED_RULE/);
 assert.match((await catalog.instructions(['audit'],[])).content,/CHECKED_RULE/);
 assert.equal(await catalog.read('audit','references/note.md'),'reference fact');
 await assert.rejects(catalog.read('../audit'));
 await assert.rejects(catalog.read('audit','../../outside.md'));
 await assert.rejects(catalog.instructions(['missing'],[]));
 await writeFile(join(root,'private.md'),'private');
 await symlink(join(root,'private.md'),join(root,'audit','references','escape.md'));
 await assert.rejects(catalog.read('audit','references/escape.md'));
});
test('read-skill appends its body without rewriting the system prefix and survives later turns',async t=>{
 const store=new AgentStore(':memory:');t.after(()=>store.close());let calls=0;const requests=[];
 const provider={async *stream(messages){requests.push(messages);calls++;if(calls===1)yield {type:'complete',message:{role:'assistant',content:null,tool_calls:[{id:'load',type:'function',function:{name:'read-skill',arguments:'{"name":"training-plan-audit"}'}}]}};else yield {type:'complete',message:{role:'assistant',content:'loaded'}};}};
 const context={threadId:'skill-test',resourceId:'test',runToken:randomUUID()};
 const runtime=new AgentRuntime({store,provider,tools:async()=>({'read-skill':readSkillTool}),instructions:async ()=>'stable-system'});
 for await(const event of await runtime.runTurn([{role:'user',content:'fixture'}],context))assert.notEqual(event.type,'error');
 assert.equal(requests[0][0].content,'stable-system');assert.equal(requests[1][0].content,'stable-system');
 const loaded=requests[1].find(message=>message.role==='tool');assert.match(loaded.content,/培养方案与毕业要求/);
 for await(const event of await runtime.runTurn([{role:'user',content:'next turn'}],{threadId:context.threadId,resourceId:context.resourceId,runToken:randomUUID(),skills:[]}))assert.notEqual(event.type,'error');
 assert.equal(requests[2][0].content,'stable-system');
 assert.equal(requests[2].filter(message=>message.role==='tool').length,1);
 assert.equal(requests[2].find(message=>message.role==='tool').content,loaded.content);
 assert.deepEqual((await store.getRun(context.runToken)).context.skills,['training-plan-audit']);
});

test('course skills are selectable and the audio capability validates bounded windows', async () => {
 const {searchCapabilitiesTool, invokeCapabilityTool} = await import('../src/runtime/tools/tool-broker.ts');
 for (const name of ['course-lookup', 'course-slides', 'course-audio']) {
  const selected = await skillCatalog.instructions([name], []);
  assert.ok(selected.content.includes(await skillCatalog.read(name)));
 }
 const namespace = 'course-materials';
 const name = 'capture-course-audio';
 const {results} = await searchCapabilitiesTool.execute({query:'录音', namespace});
 assert.equal(results[0].name, name);
 await assert.rejects(invokeCapabilityTool.execute({
  name, namespace, arguments: {courseId:42, startSec:0, durationSec:301}
 }), /durationSec/);
});
