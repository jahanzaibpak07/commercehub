"use strict";
const $=(s)=>document.querySelector(s);
let config, state, active, submitHandler;
const tagWords=new Set(["active","paid","delivered","done","completed","approved","resolved","available","enrolled","won","confirmed","passed","ready","in stock"]);
const warnWords=new Set(["pending","open","in progress","processing","new","review","scheduled","in transit","prospecting","qualified","proposal","planned","low","medium"]);
const badWords=new Set(["cancelled","lost","failed","rejected","blocked","high","urgent","closed","out of stock"]);
function node(tag,txt,cls){const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n}
async function request(path,options={}){
 const r=await fetch(path,{...options,headers:{"Content-Type":"application/json",...(options.headers||{})}});
 const data=await r.json().catch(()=>({detail:"Server returned an invalid response"}));
 if(!r.ok)throw Error(typeof data.detail==="string"?data.detail:JSON.stringify(data.detail||data));
 return data;
}
function showToast(message){const t=$("#toast");t.textContent=message;t.classList.add("show");clearTimeout(showToast.timer);showToast.timer=setTimeout(()=>t.classList.remove("show"),3000)}
const money=v=>new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:2}).format(v||0);
function display(field,val){if(val===undefined||val===null||val==="")return "—";if(field?.kind==="ref"){
 const row=state[field.entity]?.find(r=>r.id===val);
 return row?row[field.display||"name"]??("#"+val):"#"+val
 }if(field?.format==="currency")return money(val);
 return String(val).replace("T"," ");
}
function render(){
 const e=config.entities[active];$("#heading").textContent=e.label;$("#breadcrumb").textContent=config.name+" / "+e.label;$("#description").textContent=config.description;$("#collection-title").textContent=e.label;$("#new").textContent="+ Add "+e.singular.toLowerCase();$("#new").hidden=!e.creatable;
 $("#nav").replaceChildren(...Object.entries(config.entities).map(([k,v])=>{const b=node("button",v.label,k===active?"active":"");b.onclick=()=>{active=k;$("#search").value="";render()};return b}));
 $("#metrics").replaceChildren(...(config.metrics||[]).map(m=>{const rows=(state[m.entity]||[]).filter(r=>!m.field||(Array.isArray(m.matches)?m.matches.includes(r[m.field]):r[m.field]===m.matches));let value=m.total?rows.reduce((n,r)=>n+Number(r[m.total]||0),0):rows.length;const n=node("article",undefined,"metric");n.append(node("span",m.label),node("strong",m.format==="currency"?money(value):value));return n}));
 $("#actions").replaceChildren(...(config.actions||[]).map(a=>{const b=node("button",a.label,"action");b.onclick=()=>openForm(a.label,a.fields,{},data=>request("/api/actions/"+a.key,{method:"POST",body:JSON.stringify(data)}));return b}));
 if(config.apiLab){const a=node("button","Open API explorer","action");a.onclick=()=>location.assign("/docs");$("#actions").append(a)}
 renderTable();
}
function editRow(e,row){openForm("Edit "+e.singular,e.fields,row,data=>request("/api/records/"+active+"/"+row.id,{method:"PATCH",body:JSON.stringify(data)}))}
function renderBoard(e,rows){
 const board=$("#board"), table=$(".table-wrap");board.hidden=true;table.hidden=false;board.replaceChildren();
 if(config.name==="CRM & Sales"&&active==="deals"){
  board.hidden=false;table.hidden=true;
  const lanes=node("div",undefined,"board-lanes");
  for(const stage of e.fields.find(f=>f.key==="stage").options){
   const lane=node("article",undefined,"lane"),items=rows.filter(r=>r.stage===stage),title=node("h3",stage);title.append(node("span",items.length,"muted"));lane.append(title);
   for(const row of items){const card=node("section",undefined,"deal-card");card.append(node("strong",row.name),node("p",row.company),node("strong",money(row.value)),node("p","Owner: "+row.owner));const b=node("button","Edit deal","row-edit");b.onclick=()=>editRow(e,row);card.append(b);lane.append(card)}lanes.append(lane);
  }board.append(lanes);return;
 }
 const mode=config.name==="FoodLane"&&active==="menu"?"menu":config.name==="EstateGrid"&&active==="properties"?"properties":config.name==="LearnSpace"&&active==="courses"?"courses":null;
 if(!mode)return;board.hidden=false;table.hidden=true;const grid=node("div",undefined,"catalog-grid");
 for(const row of rows){const card=node("article",undefined,"catalog-card");const title=node("div",undefined,"card-title");title.append(node("strong",row.name));if(row.status)title.append(node("span",row.status,"tag"));card.append(title);
  if(mode==="menu"){card.append(node("p",row.category),node("span",money(row.price),"value"));const b=node("button","Add to cart","primary");b.disabled=row.status!=="Available";b.onclick=()=>openForm("Add "+row.name,[{key:"quantity",label:"Quantity",kind:"integer",required:true,min:1,max:50,default:1}],{},d=>request("/api/actions/add",{method:"POST",body:JSON.stringify({...d,item:row.id})}));card.append(b)}
  else if(mode==="properties"){card.append(node("p",row.location+" · "+row.type+" · "+row.bedrooms+" bedrooms"),node("span",money(row.price),"value"))}
  else{card.append(node("p",row.category+" · "+row.instructor),node("p",row.description));const b=node("button","Enroll learner","primary");b.onclick=()=>openForm("Enroll in "+row.name,[{key:"name",label:"Learner",kind:"text",required:true}],{},d=>request("/api/actions/enroll",{method:"POST",body:JSON.stringify({...d,course:row.id})}));card.append(b)}
  const edit=node("button","Edit","row-edit");edit.onclick=()=>editRow(e,row);card.append(edit);grid.append(card)
 }board.append(grid)
}
function renderTable(){
 const e=config.entities[active],q=$("#search").value.toLowerCase().trim();
 const rows=(state[active]||[]).filter(r=>e.fields.map(f=>display(f,r[f.key])).join(" ").toLowerCase().includes(q));
 $("#count").textContent=rows.length+" record"+(rows.length===1?"":"s");renderBoard(e,rows); const fields=e.columns.map(k=>e.fields.find(f=>f.key===k)).filter(Boolean);
 const hr=node("tr");fields.forEach(f=>hr.append(node("th",f.label)));if(e.editable||e.deletable)hr.append(node("th","Actions"));$("#thead").replaceChildren(hr);
 $("#tbody").replaceChildren(...rows.map(row=>{const tr=node("tr");fields.forEach(f=>{const td=node("td");const val=display(f,row[f.key]);const w=val.toLowerCase();if(f.kind==="select"){td.append(node("span",val,"tag "+(tagWords.has(w)?"good":badWords.has(w)?"bad":warnWords.has(w)?"warn":"")))}else td.textContent=val;tr.append(td)});
 if(e.editable||e.deletable){const td=node("td");if(e.editable){const b=node("button","Edit","row-edit");b.onclick=()=>openForm("Edit "+e.singular,e.fields,row,data=>request("/api/records/"+active+"/"+row.id,{method:"PATCH",body:JSON.stringify(data)}));td.append(b)}if(e.deletable){const b=node("button","Delete","row-edit");b.onclick=async()=>{if(!confirm("Delete this record?"))return;try{await request("/api/records/"+active+"/"+row.id,{method:"DELETE"});await refresh();showToast("Deleted")}catch(e){showToast(e.message)}};td.append(b)}tr.append(td)}return tr;}));$("#empty").hidden=rows.length!==0;
}
function openForm(title,fields,initial,handler){
 $("#modal-title").textContent=title;$("#error").textContent="";$("#result").hidden=true;$("#save").disabled=false;$("#save").hidden=false;$("#save").textContent="Save";submitHandler=handler;
 $("#fields").replaceChildren(...fields.map(f=>{
  const label=node("label");label.textContent=f.label+(f.required?"":" (optional)");let input;
  if(f.kind==="select"||f.kind==="ref"){
   input=node("select");const placeholder=node("option","Select…");placeholder.value="";input.append(placeholder);
   const entries=f.kind==="ref"?(state[f.entity]||[]).map(r=>[r.id,display({kind:"text"},r[f.display||"name"]??"#"+r.id)]):f.options.map(v=>[v,v]);entries.forEach(([v,t])=>{const o=node("option",t);o.value=v;input.append(o)});
  }else if(f.kind==="textarea"){input=node("textarea")}else{input=node("input");input.type=f.kind==="integer"||f.kind==="number"?"number":f.kind==="date"?"date":f.kind==="datetime-local"?"datetime-local":f.kind==="email"?"email":"text";if(f.kind==="integer"||f.kind==="number"){input.min=f.min??0;input.max=f.max??100000000;input.step=f.kind==="integer"?"1":"0.01"}}
  input.name=f.key;input.required=f.required;input.value=initial[f.key]??f.default??"";if(f.kind==="date"&&!input.value&&f.today)input.value=new Date().toISOString().slice(0,10);label.append(input);if(config.name==="DocuMind AI"&&f.key==="body"){const hint=node("span","Or load a UTF-8 .txt file","upload-helper"),file=node("input");file.type="file";file.accept=".txt,text/plain";file.addEventListener("change",async()=>{const chosen=file.files[0];if(!chosen)return;if(chosen.size>100000){$("#error").textContent="Text file too large (100 KB maximum)";file.value="";return;}input.value=await chosen.text()});label.append(hint,file)}return label;
 }));$("#dialog").showModal();
}
async function refresh(){state=await request("/api/state");render()}
$("#search").addEventListener("input",()=>config&&renderTable());
$("#new").onclick=()=>{const e=config.entities[active];openForm("New "+e.singular,e.fields,{},data=>request("/api/records/"+active,{method:"POST",body:JSON.stringify(data)}))};
$("#close").onclick=$("#cancel").onclick=()=>$("#dialog").close();
$("#form").addEventListener("submit",async(ev)=>{ev.preventDefault();$("#error").textContent="";$("#save").disabled=true;try{
 const data=Object.fromEntries(new FormData(ev.target).entries());const result=await submitHandler(data);await refresh();if(result?.output){$("#result").hidden=false;$("#result").textContent=typeof result.output==="string"?result.output:JSON.stringify(result.output,null,2);$("#save").textContent="Run again";$("#save").disabled=false;}else{$("#dialog").close();showToast(result?.message||"Saved successfully")}}catch(e){$("#error").textContent=e.message;$("#save").disabled=false}});
(async()=>{try{config=await request("/api/schema");state=await request("/api/state");active=Object.keys(config.entities)[0];document.title=config.name+" · Workspace";$("#name").textContent=config.name;$("#mark").textContent=config.mark||config.name.slice(0,2).toUpperCase();document.documentElement.style.setProperty("--accent",config.accent);document.documentElement.style.setProperty("--nav",config.nav||"#14283d");$("#foot").textContent=config.note||"Portfolio MVP · data persists in local SQLite";render()}catch(e){$("#heading").textContent="Unable to load workspace";$("#description").textContent=e.message}})();
