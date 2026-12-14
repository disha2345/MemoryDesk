const $ = (id) => document.getElementById(id);
const API = "";
const state = { customers: [], selected: null, busy: false, comparing: false, editingMemory: null, memories: [], transcript: {} };
const initials = (name) => name.split(/\s+/).map((v) => v[0]).slice(0, 2).join("").toUpperCase();
const demo = {
  "maria-chen": { ticket:"#5122", subject:"Export performance follow-up", date:"MONDAY, DECEMBER 8", note:"Maria values clear ETAs and has a board review coming up.", chats:[["agent","Hi Maria — I checked in on the async export follow-up. How are the larger datasets behaving this week?"],["user","Still taking a couple of minutes for our biggest warehouse export. The board review is Friday."],["agent","Thanks for the update. I’ve kept the earlier timeout and async export details in context, including your Friday deadline. I’ll make sure the engineering follow-up reflects that." ]] },
  "devon-wright": { ticket:"#3810", subject:"Intermittent SSO errors", date:"FRIDAY, DECEMBER 12", note:"Peak shipping season is approaching; SSO reliability is critical for 40 seats.", chats:[["agent","Hi Devon — I’m following up on the intermittent SSO errors affecting warehouse users."],["user","It happened again during the morning shift. We had the certificate issue before and can’t risk a repeat during peak shipping."],["agent","I remember the earlier SAML certificate outage and that it was resolved by rotating the certificate. This sounds similar but not identical, so I’ll treat it as a fresh investigation and flag the peak-season urgency." ]] },
  "priya-iyer": { ticket:"#1180", subject:"Project limits & CSV export", date:"TUESDAY, DECEMBER 9", note:"Priya is a solo designer on the Free plan and is careful about monthly spend.", chats:[["agent","Hi Priya — were you able to export your project data? I can also clarify the one-project limit."],["user","Yes, CSV worked. I’m still deciding whether upgrading is worth the cost while I’m just starting out."],["agent","Glad the CSV export worked. I’ll keep the budget constraint in mind and can outline the lowest-cost options without pushing you toward an upgrade." ]] }
};
function current(){ return state.customers.find(c=>c.id===state.selected); }
function toast(message){ const el=$("toast"); el.textContent=message; el.classList.add("visible"); clearTimeout(toast.timer); toast.timer=setTimeout(()=>el.classList.remove("visible"),2800); }
function safeText(tag, className, text){ const el=document.createElement(tag); if(className)el.className=className; el.textContent=text; return el; }
async function request(path, options={}) { const response=await fetch(API+path,options); const data=await response.json().catch(()=>({})); if(!response.ok) throw new Error(data.detail||`Request failed (${response.status})`); return data; }
let activeSpeech = null;
function setSpeechButton(button,speaking){button.classList.toggle("is-speaking",speaking);button.textContent=speaking?"Stop":"Listen";button.setAttribute("aria-label",speaking?"Stop reading reply aloud":"Listen to reply");button.setAttribute("aria-pressed",String(speaking));}
function stopSpeech(){if(!activeSpeech)return;const {button}=activeSpeech;activeSpeech=null;window.speechSynthesis.cancel();if(button.isConnected)setSpeechButton(button,false);}
function toggleSpeech(text,button){if(!("speechSynthesis" in window)||!("SpeechSynthesisUtterance" in window)){toast("Speech playback is not supported in this browser.");return;}if(activeSpeech?.button===button){stopSpeech();return;}stopSpeech();const utterance=new SpeechSynthesisUtterance(text),session={button,utterance};activeSpeech=session;setSpeechButton(button,true);utterance.onend=()=>{if(activeSpeech!==session)return;activeSpeech=null;setSpeechButton(button,false);};utterance.onerror=(event)=>{if(activeSpeech!==session)return;activeSpeech=null;setSpeechButton(button,false);if(event.error!=="canceled"&&event.error!=="interrupted")toast("Could not read this reply aloud.");};window.speechSynthesis.speak(utterance);}
function renderCustomers(){
  const list=$("customerList"),query=$("customerSearch").value.toLowerCase();
  list.replaceChildren();
  const filtered=state.customers.filter(c=>`${c.name} ${c.company} ${c.plan}`.toLowerCase().includes(query));
  if(!filtered.length)list.append(safeText("div","customer-empty",state.customers.length?"No matching customers.":"No customer accounts yet. Add one to get started."));
  filtered.forEach((c,i)=>{
    const sample=demo[c.id]||{},entry=document.createElement("div");
    entry.className="customer-entry";
    const card=document.createElement("button");
    card.type="button";
    card.className=`customer-card ${c.id===state.selected?"selected":""}`;
    card.disabled=state.busy||state.comparing;
    card.addEventListener("click",()=>selectCustomer(c.id));
    const top=document.createElement("div");
    top.className="customer-card-top";
    top.append(safeText("span","customer-avatar avatar-"+(i%3+1),initials(c.name)));
    const names=document.createElement("span");
    names.className="customer-names";
    names.append(safeText("strong","",c.name),safeText("span","",c.company));
    top.append(names,safeText("span","customer-arrow","↗"));
    card.append(top,safeText("span","customer-ticket",sample.subject||"Support conversation"));
    const bottom=document.createElement("div");
    bottom.className="customer-card-bottom";
    bottom.append(safeText("span","plan-tag",c.plan),safeText("span","customer-activity",sample.ticket?`Ticket ${sample.ticket}`:"New customer"));
    card.append(bottom);
    const remove=safeText("button","remove-customer-button","×");
    remove.type="button";
    remove.title=`Remove ${c.name}`;
    remove.setAttribute("aria-label",`Remove ${c.name}`);
    remove.disabled=state.busy||state.comparing;
    remove.addEventListener("click",()=>removeCustomer(c.id));
    entry.append(card,remove);
    list.append(entry);
  });
  $("customerCount").textContent=String(state.customers.length).padStart(2,"0");
}
function selectCustomer(id){ state.selected=id; state.memories=[]; renderCustomers(); renderProfile(); renderTranscript(); loadMemories(); }
function renderProfile(){
  const c=current();
  if(!c){
    $("profileAvatar").textContent="—";$("profileName").textContent="No customer selected";$("profileCompany").textContent="Add an account to begin";$("profilePlan").textContent="";$("ticketChip").textContent="NO ACCOUNT";$("threadTitle").textContent="Add a customer to get started";$("threadDate").textContent="";$("conversationDate").textContent="";$("accountNote").textContent="Add a customer account to start a support conversation.";$("accountPlan").textContent="";$("accountOpenTickets").textContent="0 accounts";$("composerHint").textContent="Add a customer account to start chatting";$("contextMode").textContent="No customer selected";$("chatInput").disabled=true;$("sendButton").disabled=true;$("demoThreadNote").hidden=true;return;
  }
  const d=demo[c.id]||{};
  $("profileAvatar").textContent=initials(c.name);
  $("profileName").textContent=c.name;
  $("profileCompany").textContent=c.company;
  $("profilePlan").textContent=`${c.plan} plan`;
  $("ticketChip").textContent=`CASE ${d.ticket||"—"}`;
  $("threadTitle").textContent=d.subject||"New conversation";
  $("threadDate").textContent=d.ticket?"Recent":"Just now";
  $("conversationDate").textContent=d.date||new Date().toLocaleDateString(undefined,{weekday:"long",month:"long",day:"numeric"}).toUpperCase();
  $("accountNote").textContent=d.note||"No account notes yet. Start a conversation to build customer context.";
  $("accountPlan").textContent=`${c.plan.toUpperCase()} ACCOUNT`;
  $("accountOpenTickets").textContent=d.ticket?"1 open ticket":"0 open tickets";
  $("composerHint").textContent=state.memory?`Replying with ${c.name.split(" ")[0]}’s saved context`:"Memory is off for this reply";
  $("contextMode").innerHTML=state.memory?'<span class="mini-spark">✦</span> Context enabled for this reply':'<span class="mini-spark muted">◌</span> Context paused for this reply';
  $("chatInput").disabled=false;
  $("sendButton").disabled=state.busy;
  $("demoThreadNote").hidden=!d.ticket;
}
function addBubble(role,text,time){const bubble=document.createElement("article");bubble.className=`message ${role}`;const cap=document.createElement("div");cap.className="message-caption";cap.append(safeText("span","message-who",role==="user"?current()?.name||"Customer":"MemoryDesk assistant"),safeText("time","message-time",time||new Date().toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"})));bubble.append(cap,safeText("p","message-body",text));if(role==="agent"){const actions=document.createElement("div");actions.className="message-actions";const listen=document.createElement("button");listen.type="button";listen.className="listen-button";listen.textContent="Listen";listen.setAttribute("aria-label","Listen to reply");listen.setAttribute("aria-pressed","false");listen.addEventListener("click",()=>toggleSpeech(text,listen));actions.append(listen);bubble.append(actions);}$("chatLog").append(bubble);}
function renderTranscript(){stopSpeech();const log=$("chatLog");log.replaceChildren();let rows=state.selected?state.transcript[state.selected]:[];if(state.selected&&!rows){rows=(demo[state.selected]?.chats||[]).map(x=>[x[0],x[1]]);state.transcript[state.selected]=rows;}try{localStorage.setItem("memorydesk-transcripts",JSON.stringify(state.transcript));}catch{}if(!rows?.length){const empty=document.createElement("div");empty.className="empty-conversation";empty.innerHTML=state.selected?'<span class="empty-orb">✦</span><h3>A fresh start</h3><p>Send a message to begin a new support conversation. Customer context will be ready when you need it.</p>':'<span class="empty-orb">✦</span><h3>No customer selected</h3><p>Add a customer account to begin a support conversation.</p>';log.append(empty);}else rows.forEach(([role,text,time])=>addBubble(role,text,time));$("chatScroll").scrollTop=$("chatScroll").scrollHeight;}
function renderMemories(){
  const list=$("memoryList");
  list.replaceChildren();
  $("memoryCount").textContent=String(state.memories.length).padStart(2,"0");
  $("ticketCount").textContent=String(state.memories.length);
  if(!state.memory||!state.memories.length){
    const empty=document.createElement("div");
    empty.className="memory-empty";
    empty.append(
      safeText("span","memory-empty-icon",state.memory?"✧":"◌"),
      safeText("strong","",state.memory?"No saved context yet":"Memory is paused"),
      safeText("p","",state.memory?"Seed the demo history or start chatting to build a useful customer record.":"Turn memory on to use this customer's saved support history.")
    );
    list.append(empty);
    return;
  }
  state.memories.slice(0,8).forEach((memory,index)=>{
    const item=document.createElement("article");
    item.className="memory-item";
    item.append(safeText("span","memory-item-index",String(index+1).padStart(2,"0")));
    item.append(safeText("p","",memory.text));
    const metadata=document.createElement("div");
    metadata.className="memory-item-meta";
    metadata.append(safeText("span","memory-source",memory.source||"Support interaction"));
    if(memory.date)metadata.append(safeText("span","memory-date",formatMemoryDate(memory.date)));
    item.append(metadata);
    item.append(safeText("span","memory-type",(memory.type||"CUSTOMER CONTEXT").replaceAll("_"," ").toUpperCase()));
    const actions=document.createElement("div");
    actions.className="memory-item-actions";
    const pin=safeText("button","memory-action-button",memory.pinned?"★ Pinned":"☆ Pin");
    pin.type="button";
    pin.classList.toggle("is-pinned",Boolean(memory.pinned));
    pin.setAttribute("aria-pressed",String(Boolean(memory.pinned)));
    pin.addEventListener("click",()=>setMemoryPinned(memory,!memory.pinned));
    const edit=safeText("button","memory-action-button","Edit");
    edit.type="button";
    edit.disabled=!memory.editable;
    edit.title=memory.editable?"Correct this memory":"Derived memories cannot be edited";
    edit.addEventListener("click",()=>openMemoryEditor(memory));
    const forget=safeText("button","memory-action-button forget-memory","Forget");
    forget.type="button";
    forget.disabled=!memory.editable;
    forget.title=memory.editable?"Forget this memory":"Derived memories cannot be forgotten";
    forget.addEventListener("click",()=>forgetMemory(memory));
    actions.append(pin,edit,forget);
    item.append(actions);
    list.append(item);
  });
}
function formatMemoryDate(value){
  const parsed=new Date(value);
  return Number.isNaN(parsed.getTime())?value:parsed.toLocaleDateString(undefined,{month:"short",day:"numeric",year:"numeric"});
}
async function loadMemories(){
  const customer=current();
  if(!customer){state.memories=[];renderMemories();return;}
  try{
    const data=await request(`/api/memories/${encodeURIComponent(customer.id)}`);
    if(state.selected!==customer.id)return;
    state.memories=data.memories||[];
    $("memoryLiveChip").innerHTML='<i></i> '+(state.memory?"ON":"OFF");
    renderMemories();
  }catch(error){
    if(state.selected===customer.id)toast(`Could not load memories: ${error.message}`);
  }
}
async function setMemoryPinned(memory,pinned){
  const customer=current();
  if(!customer||!memory.id)return;
  try{
    await request(`/api/memories/${encodeURIComponent(customer.id)}/${encodeURIComponent(memory.id)}/pin`,{
      method:"PATCH",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({pinned})
    });
    await loadMemories();
    toast(pinned?"Memory pinned for this customer":"Memory unpinned");
  }catch(error){toast(`Could not update memory: ${error.message}`);}
}
function openMemoryEditor(memory){
  if(!memory.editable)return;
  state.editingMemory=memory;
  $("memoryTextInput").value=memory.text;
  $("memoryEditDialog").showModal();
  $("memoryTextInput").focus();
}
async function saveMemoryEdit(event){
  event.preventDefault();
  const customer=current(),memory=state.editingMemory,text=$("memoryTextInput").value.trim();
  if(!customer||!memory?.id||!text)return;
  const button=$("saveMemoryEditButton");
  button.disabled=true;
  try{
    await request(`/api/memories/${encodeURIComponent(customer.id)}/${encodeURIComponent(memory.id)}`,{
      method:"PUT",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({text})
    });
    $("memoryEditDialog").close();
    state.editingMemory=null;
    await loadMemories();
    toast("Memory corrected");
  }catch(error){toast(`Could not edit memory: ${error.message}`);}
  finally{button.disabled=false;}
}
async function forgetMemory(memory){
  const customer=current();
  if(!customer||!memory.id||!confirm(`Forget this memory for ${customer.name}? It will no longer be used in future replies.`))return;
  try{
    await request(`/api/memories/${encodeURIComponent(customer.id)}/${encodeURIComponent(memory.id)}`,{method:"DELETE"});
    await loadMemories();
    toast("Memory forgotten");
  }catch(error){toast(`Could not forget memory: ${error.message}`);}
}
async function removeCustomer(id){
  if(state.busy){toast("Wait for the current reply to finish before removing an account.");return;}
  const customer=state.customers.find(c=>c.id===id);
  if(!customer||!confirm(`Remove ${customer.name} and permanently delete their saved memory and chat transcript?`))return;
  const wasSelected=state.selected===id;
  try{
    await request(`/api/customers/${encodeURIComponent(id)}`,{method:"DELETE"});
    state.customers=state.customers.filter(c=>c.id!==id);
    delete state.transcript[id];
    try{localStorage.setItem("memorydesk-transcripts",JSON.stringify(state.transcript));}catch{}
    if(wasSelected){state.selected=state.customers[0]?.id||null;state.memories=[];}
    renderCustomers();
    if(wasSelected){renderProfile();renderTranscript();await loadMemories();}
    toast(`${customer.name} removed`);
  }catch(e){toast(`Could not remove customer: ${e.message}`);}
}
function setTrace(memories){const card=$("memoryUseCard");card.classList.toggle("memory-off",!state.memory);const text=$("memoryUseText");text.textContent=!state.memory?"Memory was off. This reply used only the current conversation.":memories?.length?`${memories.length} relevant ${memories.length===1?"memory":"memories"} recalled for this reply.`:"No relevant memories were needed for this reply.";}
async function sendMessage(){
  if(state.busy||state.comparing)return;
  const customer=current(),input=$("chatInput"),message=input.value.trim();
  if(!customer||!message)return;
  state.transcript[customer.id].push(["user",message]);
  input.value="";
  renderTranscript();
  state.busy=true;
  $("sendButton").disabled=true;
  $("compareButton").disabled=true;
  $("typingRow").hidden=false;
  renderCustomers();
  $("chatScroll").scrollTop=$("chatScroll").scrollHeight;
  try{
    const data=await request("/api/chat",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({customer_id:customer.id,message,memory_enabled:state.memory})
    });
    state.transcript[customer.id].push(["agent",data.reply]);
    renderTranscript();
    setTrace(data.recalled_memories||[]);
    if(data.memory_enabled)await loadMemories();
  }catch(error){
    state.transcript[customer.id].pop();
    input.value=message;
    renderTranscript();
    toast(`Could not send: ${error.message}`);
  }finally{
    state.busy=false;
    $("sendButton").disabled=false;
    $("compareButton").disabled=false;
    $("typingRow").hidden=true;
    renderCustomers();
  }
}
async function compareReplies(){
  if(state.busy||state.comparing)return;
  const customer=current(),message=$("chatInput").value.trim();
  if(!customer||!message){toast("Add a customer message before comparing replies.");return;}
  const button=$("compareButton"),label=button.querySelector(".compare-button-label");
  state.comparing=true;
  button.disabled=true;
  label.textContent="Comparing…";
  $("sendButton").disabled=true;
  renderCustomers();
  try{
    const result=await request("/api/chat/compare",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({customer_id:customer.id,message})
    });
    $("comparisonPrompt").textContent=message;
    $("withoutMemoryReply").textContent=result.without_memory;
    $("withMemoryReply").textContent=result.with_memory;
    const sources=$("comparisonSources");
    sources.replaceChildren();
    const recalled=result.recalled_memories||[];
    if(recalled.length){
      recalled.forEach(memory=>{
        const detail=[memory.source,memory.date?formatMemoryDate(memory.date):null].filter(Boolean).join(" · ");
        sources.append(safeText("span","comparison-source-chip",detail||"Saved customer memory"));
      });
    }else{
      sources.append(safeText("span","comparison-source-empty","No saved memories were recalled for this message."));
    }
    $("comparisonDialog").showModal();
  }catch(error){toast(`Could not compare replies: ${error.message}`);}
  finally{
    state.comparing=false;
    button.disabled=false;
    label.textContent="Compare";
    $("sendButton").disabled=false;
    renderCustomers();
  }
}
const tourSteps=[
  {
    title:"Start with a customer, not a blank page.",
    copy:"Choose Maria Chen. Her history lives in a customer-specific memory bank, so this conversation starts with the right relationship in view.",
    art:"01 · THE CUSTOMER",
    callout:"The customer rail keeps every account distinct. Select “Seed history” to load the sample support timeline."
  },
  {
    title:"Bring the useful detail forward.",
    copy:"When a follow-up arrives, MemoryDesk can surface the related past ticket and show its source and age beside the remembered detail.",
    art:"02 · THE RECALL",
    callout:"Look for ticket provenance in the context panel. Pin a detail that matters, correct it when it changes, or forget it."
  },
  {
    title:"Make the difference visible.",
    copy:"Compare two drafts for the same customer message. The prompt and recent conversation stay fixed; saved customer memory is the difference.",
    art:"03 · THE PROOF",
    callout:"The comparison is a preview only. It won’t add a message to the conversation or save either draft."
  }
];
let tourStepIndex=0;
function renderTourStep(){
  const step=tourSteps[tourStepIndex];
  $("tourArtLabel").textContent=step.art;
  $("tourStepCount").textContent=`${String(tourStepIndex+1).padStart(2,"0")} / ${String(tourSteps.length).padStart(2,"0")}`;
  $("tourStepTitle").textContent=step.title;
  $("tourStepCopy").textContent=step.copy;
  $("tourCallout").textContent=step.callout;
  $("tourBackButton").disabled=tourStepIndex===0;
  $("tourNextLabel").textContent=tourStepIndex===tourSteps.length-1?"Compare replies":"Next step";
  const dots=$("tourProgressDots");
  dots.replaceChildren();
  tourSteps.forEach((_,index)=>{
    const dot=safeText("span",`tour-progress-dot${index===tourStepIndex?" is-current":""}`,"");
    dots.append(dot);
  });
}
function startDemoTour(){
  const customer=state.customers.find(item=>item.id==="maria-chen")||state.customers[0];
  if(customer&&state.selected!==customer.id)selectCustomer(customer.id);
  tourStepIndex=0;
  renderTourStep();
  $("demoTourDialog").showModal();
}
async function advanceDemoTour(){
  if(tourStepIndex<tourSteps.length-1){
    tourStepIndex+=1;
    renderTourStep();
    return;
  }
  $("demoTourDialog").close();
  $("chatInput").value="The large export is still slow ahead of our board review.";
  await compareReplies();
}
$("chatForm").addEventListener("submit",e=>{e.preventDefault();sendMessage();});$("chatInput").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("chatForm").requestSubmit();}});
$("compareButton").addEventListener("click",compareReplies);
$("closeComparisonButton").addEventListener("click",()=>$("comparisonDialog").close());
$("doneComparisonButton").addEventListener("click",()=>$("comparisonDialog").close());
$("memoryEditForm").addEventListener("submit",saveMemoryEdit);
$("closeMemoryEditButton").addEventListener("click",()=>$("memoryEditDialog").close());
$("cancelMemoryEditButton").addEventListener("click",()=>$("memoryEditDialog").close());
$("memoryEditDialog").addEventListener("close",()=>{state.editingMemory=null;});
$("demoTourButton").addEventListener("click",startDemoTour);
$("closeTourButton").addEventListener("click",()=>$("demoTourDialog").close());
$("tourBackButton").addEventListener("click",()=>{if(tourStepIndex>0){tourStepIndex-=1;renderTourStep();}});
$("tourNextButton").addEventListener("click",advanceDemoTour);
$("memoryToggle").addEventListener("change",e=>{state.memory=e.target.checked;$("memoryState").textContent=state.memory?"ON":"OFF";$("memoryLiveChip").innerHTML=`<i></i> ${state.memory?"ON":"OFF"}`;renderProfile();renderMemories();setTrace([]);});
$("addCustomerButton").addEventListener("click",()=>$("addCustomerDialog").showModal());$("closeAddCustomerButton").addEventListener("click",()=>$("addCustomerDialog").close());$("cancelAddCustomerButton").addEventListener("click",()=>$("addCustomerDialog").close());$("addCustomerForm").addEventListener("submit",async e=>{e.preventDefault();const form=e.currentTarget,submit=form.querySelector('button[type="submit"]');submit.disabled=true;try{const customer=await request("/api/customers",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(Object.fromEntries(new FormData(form)))});state.customers.push(customer);state.transcript[customer.id]=[];state.selected=customer.id;state.memories=[];try{localStorage.setItem("memorydesk-transcripts",JSON.stringify(state.transcript));}catch{}form.reset();$("customerPlanInput").value="Free";$("addCustomerDialog").close();renderCustomers();renderProfile();renderTranscript();await loadMemories();toast(`${customer.name} added`);}catch(error){toast(`Could not add customer: ${error.message}`);}finally{submit.disabled=false;}});$("customerSearch").addEventListener("input",renderCustomers);$("refreshButton").addEventListener("click",async()=>{try{state.customers=await request("/api/customers");if(!state.customers.some(c=>c.id===state.selected))state.selected=state.customers[0]?.id||null;renderCustomers();renderProfile();renderTranscript();await loadMemories();toast("Workspace is up to date");}catch(e){toast(e.message);}});$("refreshMemoriesButton").addEventListener("click",loadMemories);
$("clearThreadButton").addEventListener("click",async()=>{if(!current())return;try{await request(`/api/reset-session/${encodeURIComponent(state.selected)}`,{method:"POST"});state.transcript[state.selected]=[];renderTranscript();setTrace([]);toast("Conversation cleared. Saved context is untouched.");}catch(e){toast(e.message);}});
$("seedButton").addEventListener("click",async()=>{const btn=$("seedButton");btn.disabled=true;btn.textContent="Loading…";try{await request("/api/seed",{method:"POST"});await loadMemories();toast("Sample demo history loaded");}catch(e){toast(`Could not load history: ${e.message}`);}finally{btn.disabled=false;btn.textContent="Seed history";}});
$("clearMemoryButton").addEventListener("click",async()=>{if(!confirm("Clear saved memory for all customer accounts? This cannot be undone."))return;try{await request("/api/reset-all",{method:"POST"});state.memories=[];renderMemories();toast("Saved memories cleared");}catch(e){toast(`Could not clear memories: ${e.message}`);}});
$("threadMenuButton").addEventListener("click",()=>toast("You’re viewing the latest support thread"));document.addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();$("customerSearch").focus();}});
async function init(){state.memory=true;try{state.transcript=JSON.parse(localStorage.getItem("memorydesk-transcripts")||"{}");}catch{state.transcript={};}try{state.customers=await request("/api/customers");$("systemStateLabel").textContent="Workspace ready";$("systemState").classList.add("ready");}catch(e){$("systemStateLabel").textContent="Could not connect";$("systemState").classList.add("error");toast("Start the MemoryDesk server to connect this workspace.");return;}state.selected=state.customers[0]?.id;renderCustomers();renderProfile();renderTranscript();loadMemories();request("/api/health").then(d=>{if(d.mode==="demo"){$("systemStateLabel").textContent="Demo mode · ready";}}).catch(()=>{});}
init();
