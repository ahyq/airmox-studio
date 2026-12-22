(() => {
  'use strict';
  const $ = (s, root=document) => root.querySelector(s);
  const $$ = (s, root=document) => [...root.querySelectorAll(s)];
  const state = { dashboard: null, poller: null, activeJobId: null, activeDoc: 'start' };
  const escapeHTML = (value) => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const fmt = (value) => new Intl.NumberFormat('en-US').format(Number(value || 0));
  const dateFmt = (value) => { if (!value) return '—'; const date = new Date(value); return Number.isNaN(date.getTime()) ? '—' : date.toLocaleDateString('ar-EG'); };
  const bytesFmt = (value) => { const n=Number(value||0); if(n<1024)return `${n} B`;if(n<1048576)return `${(n/1024).toFixed(1)} KB`;return `${(n/1048576).toFixed(1)} MB`; };
  const statusMap = {created:'تم الإنشاء',ready:'جاهز',training:'قيد التدريب',interrupted:'انقطع',paused:'متوقف',error:'خطأ',queued:'في الانتظار',running:'قيد التشغيل',completed:'مكتمل',stopped:'توقف آمن',failed:'فشل',rejected:'مرفوض'};

  function toast(message, error=false) {
    const node=document.createElement('div');node.className='toast'+(error?' error':'');node.textContent=message;$('#toastContainer').appendChild(node);
    setTimeout(()=>{node.style.opacity='0';node.style.transform='translateY(6px)';setTimeout(()=>node.remove(),220);},3600);
  }
  async function api(path, options={}) {
    const headers = new Headers(options.headers || {});
    if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) headers.set('Content-Type','application/json');
    const response = await fetch(path,{...options,headers,credentials:'same-origin'});
    let data={};try{data=await response.json();}catch{}
    if(response.status===401){location.href='/login';throw new Error('انتهت الجلسة.');}
    if(!response.ok) throw new Error(data.detail || data.message || `HTTP ${response.status}`);
    return data;
  }
  function openModal(id){$('#'+id)?.classList.add('open');}
  function closeModal(id){$('#'+id)?.classList.remove('open');}
  function showView(view) {
    $$('.view-section').forEach(el=>el.classList.toggle('active',el.id==='view-'+view));
    $$('.nav-link[data-view]').forEach(el=>el.classList.toggle('active',el.dataset.view===view));
    const active=$(`.nav-link[data-view="${view}"]`);$('#pageCrumb').textContent=active?.querySelector('span:nth-child(2)')?.textContent || (view==='overview'?'نظرة عامة':view);
    history.replaceState(null,'','#'+view);$('#sidebar').classList.remove('open');
    if(view==='docs') renderDoc(state.activeDoc); if(view==='training') refreshJobs();
  }
  function statusPill(status){return `<span class="status-pill ${['failed','error'].includes(status)?'failed':''}">${escapeHTML(statusMap[status]||status||'—')}</span>`;}
  function renderRecentModels(models){
    const root=$('#recentModels');
    if(!models.length){root.innerHTML='<div class="empty-inline">لا توجد نماذج حتى الآن. أنشئ نموذجك الأول للبدء.</div>';return;}
    root.innerHTML=models.slice(0,5).map(m=>`<div class="table-row"><div><b>${escapeHTML(m.name)}</b><small>${escapeHTML(m.description||'بدون وصف')}</small></div><div>${statusPill(m.status)}</div><span>${m.config?.n_layers||'?'} طبقات · ${m.config?.d_model||'?'} عرض</span><span>${dateFmt(m.created_at)}</span><button class="text-action" data-use-model="${m.id}" title="استخدام">↗</button></div>`).join('');
  }
  function renderModels(models){
    const root=$('#modelGrid'),query=($('#modelSearch')?.value||'').trim().toLowerCase();const filtered=models.filter(m=>m.name.toLowerCase().includes(query));
    $('#modelCount').textContent=`${models.length} نموذج`;
    if(!filtered.length){root.innerHTML='<div class="empty-state"><span>⬡</span><b>لا توجد نتائج</b><p>أنشئ نموذجاً أو غيّر كلمات البحث.</p><button class="btn btn-secondary" id="emptyCreateModel">إنشاء نموذج</button></div>';return;}
    root.innerHTML=filtered.map(m=>`<article class="model-card"><div class="model-card-top"><span class="model-glyph">⬡</span>${statusPill(m.status)}</div><h3>${escapeHTML(m.name)}</h3><p>${escapeHTML(m.description||'نموذج لغوي جديد')}</p><div class="model-meta"><span class="meta-chip">${m.config?.n_layers||'?'} Layers</span><span class="meta-chip">${m.config?.d_model||'?'} Width</span><span class="meta-chip">${m.config?.block_size||'?'} Context</span><span class="meta-chip">Byte GPT</span></div><div class="model-card-actions"><button data-use-model="${m.id}">فتح في التدريب ←</button><button data-delete-model="${m.id}">حذف النموذج</button></div></article>`).join('');
  }
  function renderDatasets(datasets){
    const root=$('#datasetList');$('#datasetCount').textContent=`${datasets.length} ملف`;
    if(!datasets.length){root.innerHTML='<div class="empty-inline">لم ترفع أي ملفات بعد.</div>';return;}
    root.innerHTML=datasets.map(d=>`<div class="dataset-row"><span class="file-icon">▤</span><div class="dataset-row-main"><b>${escapeHTML(d.name)}</b><small>${escapeHTML(d.filename)}</small></div><span class="row-meta">${bytesFmt(d.bytes_count)}</span><span class="row-meta">${dateFmt(d.created_at)}</span><div class="row-actions"><button data-delete-dataset="${d.id}">حذف</button></div></div>`).join('');
  }
  function renderKeys(keys){
    const root=$('#keyList');$('#keyCount').textContent=`${keys.length} مفتاح`;
    if(!keys.length){root.innerHTML='<div class="empty-inline">لا توجد مفاتيح حتى الآن.</div>';return;}
    root.innerHTML=keys.map(k=>`<div class="key-row ${k.revoked_at?'key-revoked':''}"><span class="key-badge">⌘</span><div class="key-main"><b>${escapeHTML(k.name)}</b><small class="key-prefix">${escapeHTML(k.prefix)}•••••••••••• · ${({telegram:'Telegram',website:'موقع ويب',mobile:'تطبيق هاتف',python:'Python',general:'عام'}[k.purpose]||'عام')}</small></div><span class="row-meta">${escapeHTML(k.model_name)}</span><span class="key-status ${k.revoked_at?'revoked':''}">${k.revoked_at?'ملغي':'فعال'}</span><span class="row-meta">${dateFmt(k.created_at)}</span>${k.revoked_at?'':`<div class="row-actions"><button data-revoke-key="${k.id}">إلغاء</button></div>`}</div>`).join('');
  }
  function renderJobs(jobs){
    const root=$('#jobsHistory');
    if(!jobs.length){root.innerHTML='<div class="empty-inline">لا توجد تجارب سابقة.</div>';return;}
    const models=state.dashboard?.models||[];
    root.innerHTML=jobs.map(j=>{const model=models.find(m=>m.id===j.model_id);return `<div class="table-row job-table-row"><div><b>${escapeHTML(model?.name||'نموذج')}</b><small>${escapeHTML(j.id.slice(0,8))}</small></div><div>${statusPill(j.status)}</div><span>${fmt(j.tokens_seen)}</span><span>${j.loss==null?'—':Number(j.loss).toFixed(4)}</span><span>${dateFmt(j.created_at)}</span></div>`;}).join('');
  }
  function fillSelects(){
    const models=state.dashboard?.models||[],datasets=state.dashboard?.datasets||[];
    const modelOptions='<option value="">اختر نموذجاً...</option>'+models.map(m=>`<option value="${m.id}">${escapeHTML(m.name)} (${escapeHTML(statusMap[m.status]||m.status)})</option>`).join('');
    const datasetOptions='<option value="">اختر البيانات...</option>'+datasets.map(d=>`<option value="${d.id}">${escapeHTML(d.name)} — ${bytesFmt(d.bytes_count)}</option>`).join('');
    $('#trainingModel').innerHTML=modelOptions;$('#keyModel').innerHTML=modelOptions;$('#trainingDataset').innerHTML=datasetOptions;
  }
  async function loadDashboard(){
    const data=await api('/api/dashboard');state.dashboard=data;
    const email=data.user.email;$('#sidebarEmail').textContent=email;$('#settingsEmail').textContent=email;
    const letter=(email[0]||'A').toUpperCase();$('#userAvatar').textContent=letter;$('#topAvatar').textContent=letter;$('#welcomeName').textContent=email.split('@')[0]+'، أهلاً بك.';
    $('#statModels').textContent=fmt(data.stats.models);$('#statDatasets').textContent=fmt(data.stats.datasets);$('#statKeys').textContent=fmt(data.stats.keys);$('#statActive').textContent=fmt(data.stats.active_jobs);
    renderRecentModels(data.models);renderModels(data.models);renderDatasets(data.datasets);renderKeys(data.keys);renderJobs(data.jobs);fillSelects();
    const live=data.jobs.find(j=>j.status==='running')||data.jobs[0];if(live){state.activeJobId=live.id;renderMonitor(live);if(live.status==='running')startPolling();}
  }
  function renderMonitor(job){
    if(!job){$('#monitorEmpty').classList.remove('hidden');$('#monitorContent').classList.add('hidden');return;}
    const model=state.dashboard?.models.find(m=>m.id===job.model_id);
    $('#monitorEmpty').classList.add('hidden');$('#monitorContent').classList.remove('hidden');
    $('#jobModelName').textContent=model?.name||'نموذج';$('#jobStatus').textContent=statusMap[job.status]||job.status;$('#jobStatus').className='status-pill '+(['failed','error'].includes(job.status)?'failed':'');
    const percent=Math.min(100,Math.round(100*Number(job.tokens_seen||0)/Math.max(1,Number(job.target_tokens||1))));$('#jobPercent').textContent=percent+'%';$('#jobProgress').style.width=percent+'%';
    $('#jobTokens').textContent=fmt(job.tokens_seen);$('#jobSteps').textContent=fmt(job.step);$('#jobLoss').textContent=job.loss==null?'—':Number(job.loss).toFixed(4);$('#jobTarget').textContent=fmt(job.target_tokens);
    $('#jobLogText').textContent=job.error|| (job.status==='running'?'تُحدّث الأوزان ويحفظ النظام checkpoint دورياً.':`حالة المهمة: ${statusMap[job.status]||job.status}.`);
    $('#stopTrainingBtn').classList.toggle('hidden',job.status!=='running');
  }
  async function refreshJobs(){
    if(!state.dashboard)return;const d=await api('/api/dashboard');state.dashboard=d;renderJobs(d.jobs);
    const job=(d.jobs||[]).find(j=>j.id===state.activeJobId)||(d.jobs||[]).find(j=>j.status==='running');if(job){state.activeJobId=job.id;renderMonitor(job);if(job.status==='running')startPolling();else stopPolling();}
    $('#statActive').textContent=fmt(d.stats.active_jobs);
  }
  function startPolling(){if(state.poller)return;state.poller=setInterval(()=>refreshJobs().catch(()=>{}),1800);}
  function stopPolling(){if(state.poller){clearInterval(state.poller);state.poller=null;}}
  function renderDoc(id){const doc=window.AIRMOX_DOCS?.[id]||window.AIRMOX_DOCS.start;state.activeDoc=id;$('#docsContent').innerHTML=`<div class="eyebrow">AIRMOX DOCUMENTATION</div><h2>${doc.title}</h2>${doc.body}`;$$('.docs-nav-item').forEach(b=>b.classList.toggle('active',b.dataset.doc===id));}

  // Navigation and global actions
  $$('.nav-link[data-view]').forEach(button=>button.addEventListener('click',()=>showView(button.dataset.view)));
  $$('[data-go]').forEach(button=>button.addEventListener('click',()=>showView(button.dataset.go)));
  $('#mobileMenu').addEventListener('click',()=>$('#sidebar').classList.add('open'));
  $('#sidebarClose').addEventListener('click',()=>$('#sidebar').classList.remove('open'));
  $('#helpShortcut').addEventListener('click',()=>{showView('docs');renderDoc('start');});
  $('#logoutBtn').addEventListener('click',logout);$('#settingsLogout').addEventListener('click',logout);
  async function logout(){try{await api('/auth/logout',{method:'POST'});}finally{location.href='/login';}}
  $$('[data-close-modal]').forEach(button=>button.addEventListener('click',()=>closeModal(button.dataset.closeModal)));
  $$('.modal-backdrop').forEach(backdrop=>backdrop.addEventListener('click',e=>{if(e.target===backdrop)backdrop.classList.remove('open');}));
  document.addEventListener('keydown',e=>{if(e.key==='Escape')$$('.modal-backdrop.open').forEach(m=>m.classList.remove('open'));});

  // Model creation
  $('#openModelModal').addEventListener('click',()=>openModal('modelModal'));
  $('#emptyCreateModel').addEventListener('click',()=>openModal('modelModal'));
  $('#modelGrid').addEventListener('click',e=>{if(e.target.closest('#emptyCreateModel'))openModal('modelModal');});
  $('#modelForm').addEventListener('submit',async e=>{
    e.preventDefault();const btn=e.currentTarget.querySelector('[type=submit]');btn.disabled=true;
    try{const payload={name:$('#modelName').value,description:$('#modelDescription').value,d_model:Number($('#modelWidth').value),n_layers:Number($('#modelLayers').value),n_heads:Number($('#modelHeads').value),block_size:Number($('#modelBlock').value)};const result=await api('/api/models',{method:'POST',body:JSON.stringify(payload)});toast(`تم إنشاء ${result.name} · ${fmt(result.parameters)} معامل`);closeModal('modelModal');e.currentTarget.reset();await loadDashboard();showView('models');}
    catch(err){toast(err.message,true);}finally{btn.disabled=false;}
  });
  $('#modelSearch').addEventListener('input',()=>renderModels(state.dashboard?.models||[]));
  $('#modelGrid').addEventListener('click',async e=>{
    const use=e.target.closest('[data-use-model]');if(use){showView('training');$('#trainingModel').value=use.dataset.useModel;return;}
    const del=e.target.closest('[data-delete-model]');if(del){if(!confirm('حذف النموذج وكل المهام والمفاتيح التابعة له؟'))return;try{await api('/api/models/'+del.dataset.deleteModel,{method:'DELETE'});toast('تم حذف النموذج.');await loadDashboard();}catch(err){toast(err.message,true);}}
  });
  $('#recentModels').addEventListener('click',e=>{const btn=e.target.closest('[data-use-model]');if(btn){showView('training');$('#trainingModel').value=btn.dataset.useModel;}});

  // Dataset upload
  const uploadZone=$('#uploadZone'),datasetFile=$('#datasetFile');$('#triggerUpload').addEventListener('click',()=>datasetFile.click());uploadZone.addEventListener('click',()=>datasetFile.click());
  uploadZone.addEventListener('dragover',e=>{e.preventDefault();uploadZone.classList.add('dragover');});uploadZone.addEventListener('dragleave',()=>uploadZone.classList.remove('dragover'));
  uploadZone.addEventListener('drop',e=>{e.preventDefault();uploadZone.classList.remove('dragover');if(e.dataTransfer.files[0])uploadOne(e.dataTransfer.files[0]);});
  datasetFile.addEventListener('change',()=>{if(datasetFile.files[0])uploadOne(datasetFile.files[0]);datasetFile.value='';});
  async function uploadOne(file){const form=new FormData();form.append('file',file);try{toast('جارٍ رفع الملف...');const data=await api('/api/datasets',{method:'POST',body:form});toast(`تم رفع ${data.name}.`);await loadDashboard();}catch(err){toast(err.message,true);}}
  $('#datasetList').addEventListener('click',async e=>{const btn=e.target.closest('[data-delete-dataset]');if(!btn)return;if(!confirm('حذف مجموعة البيانات؟'))return;try{await api('/api/datasets/'+btn.dataset.deleteDataset,{method:'DELETE'});toast('تم حذف الملف.');await loadDashboard();}catch(err){toast(err.message,true);}});

  // Training
  $('#trainingForm').addEventListener('submit',async e=>{
    e.preventDefault();if(!$('#trainingConfirm').checked){toast('أكد فهمك لاستهلاك الموارد أولاً.',true);return;}
    const btn=$('#startTrainingBtn');btn.disabled=true;
    try{const payload={model_id:$('#trainingModel').value,dataset_id:$('#trainingDataset').value,target_tokens:Number($('#targetTokens').value),batch_size:Number($('#batchSize').value),learning_rate:Number($('#learningRate').value),checkpoint_every:Number($('#checkpointEvery').value)};const data=await api('/api/training/start',{method:'POST',body:JSON.stringify(payload)});state.activeJobId=data.id;toast('بدأت مهمة التدريب الفعلية.');await refreshJobs();startPolling();}
    catch(err){toast(err.message,true);}finally{btn.disabled=false;}
  });
  $('#stopTrainingBtn').addEventListener('click',async()=>{if(!state.activeJobId)return;try{const data=await api(`/api/training/${state.activeJobId}/stop`,{method:'POST'});toast(data.message);$('#stopTrainingBtn').disabled=true;}catch(err){toast(err.message,true);}});

  // API keys
  $('#openKeyModal').addEventListener('click',()=>{fillSelects();openModal('keyModal');});
  $('#keyForm').addEventListener('submit',async e=>{e.preventDefault();const btn=e.currentTarget.querySelector('[type=submit]');btn.disabled=true;try{const data=await api('/api/keys',{method:'POST',body:JSON.stringify({name:$('#keyName').value,model_id:$('#keyModel').value,purpose:$('#keyType').value})});$('#newApiKey').textContent=data.api_key;$('#keyUsageCode').textContent=integrationCode(data.purpose);closeModal('keyModal');openModal('revealKeyModal');e.currentTarget.reset();toast('تم إصدار المفتاح. انسخه الآن.');await loadDashboard();}catch(err){toast(err.message,true);}finally{btn.disabled=false;}});
  $('#copyNewKey').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('#newApiKey').textContent);toast('تم نسخ المفتاح.');}catch{toast('تعذر النسخ؛ حدد المفتاح يدوياً.',true);}});
  function integrationCode(type){
    const base=location.origin;
    const snippets={
      telegram:`# pip install -e '.[telegram]'
# export TELEGRAM_BOT_TOKEN='token-from-BotFather'
# export AIRMOX_API_KEY='paste-your-server-key'
# export AIRM0X_BASE_URL='${base}'
python examples/telegram_bot.py`,
      website:`# Keep this code on your website BACKEND, never in browser JavaScript.
import os
from key import AirmoxConnection

connection = AirmoxConnection.from_values(
    api_key=os.environ['AIRMOX_API_KEY'],
    base_url='${base}',
)
print(connection.ask('Hello from my website'))`,
      mobile:`# Mobile apps should call YOUR backend. Do not embed the permanent API key in an APK.
# Your backend stores AIRMOX_API_KEY securely and calls:
POST ${base}/v1/chat/completions
Authorization: Bearer $AIRMOX_API_KEY
Content-Type: application/json

{ "prompt": "Hello", "max_tokens": 100 }`,
      python:`# Set AIRMOX_API_KEY and AIRM0X_BASE_URL in the environment.
from key import AirmoxConnection

client = AirmoxConnection.from_environment()
print(client.verify())
print(client.ask('Hello from Python'))`,
      general:`# Server-issued key. Store this in a secret manager or environment variable.
export AIRMOX_API_KEY='paste-the-key-shown-once'
export AIRM0X_BASE_URL='${base}'
python key.py verify`
    };return snippets[type]||snippets.general;
  }
  $('#copyKeyCode').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('#keyUsageCode').textContent);toast('تم نسخ كود الربط.');}catch{toast('تعذر النسخ؛ حدد الكود يدوياً.',true);}});
  $('#keyList').addEventListener('click',async e=>{const btn=e.target.closest('[data-revoke-key]');if(!btn)return;if(!confirm('إلغاء المفتاح؟ لن يعمل بعد ذلك.'))return;try{await api('/api/keys/'+btn.dataset.revokeKey,{method:'DELETE'});toast('تم إلغاء المفتاح.');await loadDashboard();}catch(err){toast(err.message,true);}});

  // Documentation and copy buttons
  $$('.docs-nav-item').forEach(button=>button.addEventListener('click',()=>renderDoc(button.dataset.doc)));
  $$('[data-open-doc]').forEach(button=>button.addEventListener('click',()=>{showView('docs');renderDoc(button.dataset.openDoc);}));
  document.addEventListener('click',async e=>{const button=e.target.closest('[data-copy]');if(!button)return;try{await navigator.clipboard.writeText(button.dataset.copy);toast('تم النسخ.');}catch{toast('تعذر النسخ.',true);}});

  // Initial workspace load
  const hash=location.hash.replace('#','');if(['overview','models','datasets','training','keys','integrations','docs','settings'].includes(hash))showView(hash);
  loadDashboard().catch(err=>{toast(err.message,true);});renderDoc('start');
})();
