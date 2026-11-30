const $ = (id) => document.getElementById(id);
const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (char) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
let inactivityTimer;
function resetSession() { $('result').classList.add('hidden'); $('scan-screen').classList.remove('hidden'); $('result').innerHTML = ''; $('code').value = ''; $('error').textContent = ''; window.scrollTo({top:0,behavior:'smooth'}); }
function touchSession() { clearTimeout(inactivityTimer); inactivityTimer = setTimeout(resetSession, 120000); }
async function json(url, options) { const r = await fetch(url, options); if (!r.ok) throw new Error((await r.json()).detail || 'İstek başarısız'); return r.json(); }
async function show(code) {
  touchSession(); $('error').textContent='';
  try {
    const match = await json('/api/resolve', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code})});
    if (!match.lot_id) { $('error').textContent=match.message+' Parti kodunu girin.'; return; }
    const [p,t,forward] = await Promise.all([json('/api/lots/'+encodeURIComponent(match.lot_id)), json('/api/lots/'+encodeURIComponent(match.lot_id)+'/trace?direction=backward'), json('/api/lots/'+encodeURIComponent(match.lot_id)+'/trace?direction=forward')]);
    const warnings = {'gluten':'Gluten içerir: buğday unu','süt':'Süt içerir: süt tozu','fındık':'Fındık içerir','bilgi_yetersiz':'Çapraz temas bilgisi eksik; güvenli sonucu verilemez.'};
    const steps = [...t.nodes.filter(n=>!['finished_lot'].includes(n.type)), ...forward.nodes.filter(n=>['transport','market'].includes(n.type))];
    $('result').innerHTML = `<button class="back" id="back-scan">← Yeni ürün okut</button><p class="eyebrow">ÜRÜN PASAPORTU · SENTETİK DEMO</p><h2>${escapeHtml(p.name)}</h2><p class="meta">Parti ${escapeHtml(p.lot_id)} · Kaynak ilişkileri ${t.edges.length} kayıt</p><div class="grid"><div class="card"><h3>İçerik ve uyarılar</h3><p>${p.ingredients.map(escapeHtml).join(', ')}</p>${p.warnings.map(w=>`<span class="pill ${w==='bilgi_yetersiz'?'unknown':''}">${escapeHtml(warnings[w]||w)}</span>`).join('')}<p class="status">100 g'da ${p.carbs_per_100g} g; 30 g porsiyonda ${p.carbs_per_serving_g} g karbonhidrat. Bu bilgi kişisel beslenme önerisi değildir.</p></div><div class="card"><h3>Doğrulama durumu</h3><p>Blockchain: ${escapeHtml(p.blockchain_status)}</p><p>GraphRAG: ${escapeHtml(p.graphrag_status)}</p><p class="status">Bu kayıtlar ve kuruluşlar hayalîdir.</p></div></div><div class="card" style="margin-top:18px"><h3>Üretim geçmişi</h3><div class="trace">${steps.map(n=>`<div class="trace-item"><small>${escapeHtml(n.type)}</small><strong>${escapeHtml(n.label)}</strong></div>`).join('')}</div><p class="status">Kaynak: ${[...new Set([...t.edges,...forward.edges].map(e=>e.source_id))].map(id=>`<button class="evidence-link" data-id="${escapeHtml(id)}">${escapeHtml(id)}</button>`).join(' ')}<span id="evidence-detail"></span></p></div>`;
    $('scan-screen').classList.add('hidden'); $('result').classList.remove('hidden'); $('back-scan').addEventListener('click',resetSession); $('result').querySelectorAll('.evidence-link').forEach(b=>b.addEventListener('click', async()=>{try{const e=await json('/api/evidence/'+encodeURIComponent(b.dataset.id));$('evidence-detail').textContent=' '+e.title+': '+e.body;}catch{$('evidence-detail').textContent=' Bu kaynak için ayrıntılı belge henüz bulunmuyor.'}})); $('result').scrollIntoView({behavior:'smooth'});
  } catch(e) { $('error').textContent=e.message; }
}
$('scan-form').addEventListener('submit',(event)=>{event.preventDefault();show($('code').value)});
json('/api/products').then(products=>{ $('samples').innerHTML = products.map(p=>`<button data-code="FC-${escapeHtml(p.code)}">${escapeHtml(p.name)}</button>`).join(''); $('samples').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>show(b.dataset.code))); }).catch(()=>{$('error').textContent='Demo ürünleri yüklenemedi.'});
['pointerdown','keydown'].forEach(e=>document.addEventListener(e,touchSession)); touchSession();
