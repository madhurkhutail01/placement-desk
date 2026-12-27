const $ = selector => document.querySelector(selector);
const form = $('form'), modal = $('dialog');
const stages = ['Applied','Assessment','Interview','Offer','Rejected'];
for (const stage of stages) {
  $('#filter').add(new Option(stage,stage));
  form.elements.stage.add(new Option(stage,stage));
}
let rows = [], current = null, dueOnly = false;

function today() {
  const d = new Date();
  return [d.getFullYear(), String(d.getMonth()+1).padStart(2,'0'),
          String(d.getDate()).padStart(2,'0')].join('-');
}
function pending(row) {
  return row.due && row.due <= today() && !['Offer','Rejected'].includes(row.stage);
}
function render() {
  $('#total').textContent = rows.length;
  $('#pending').textContent = rows.filter(pending).length;
  $('#interviews').textContent = rows.filter(r => r.stage === 'Interview').length;
  $('#offers').textContent = rows.filter(r => r.stage === 'Offer').length;
  const query = $('#search').value.trim().toLowerCase();
  const stage = $('#filter').value;
  const list = $('#list');
  list.replaceChildren();
  for (const row of rows) {
    if (!(row.company+' '+row.role).toLowerCase().includes(query)) continue;
    if ((stage && row.stage !== stage) || (dueOnly && !pending(row))) continue;
    const card = document.createElement('article');
    card.innerHTML = '<i></i><div><b></b><p></p></div><span></span><time></time><button class="light">Edit</button>';
    card.querySelector('i').textContent = row.company.slice(0,1).toUpperCase();
    card.querySelector('b').textContent = row.company;
    card.querySelector('p').textContent = row.role;
    const badge = card.querySelector('span');
    badge.textContent = badge.className = row.stage;
    const time = card.querySelector('time');
    time.textContent = ['Offer','Rejected'].includes(row.stage) ? 'Closed' :
      row.due ? new Date(row.due+'T12:00').toLocaleDateString('en-GB',
        {day:'numeric',month:'short',year:'numeric'}) : 'No date';
    if (pending(row)) time.className = 'urgent';
    card.querySelector('button').onclick = () => editor(row);
    list.append(card);
  }
  if (!list.childElementCount) list.textContent = rows.length ?
    'No matches. Try clearing the filters.' : 'Add your first application to start tracking.';
}
function editor(row) {
  current = row;
  form.reset();
  $('#error').textContent = '';
  $('h2').textContent = row ? 'Edit application' : 'New application';
  $('#remove').hidden = !row;
  if (row) for (const field of ['company','role','stage','due','notes'])
    form.elements[field].value = row[field];
  modal.showModal();
}
async function sync(action) {
  $('#save').disabled = $('#remove').disabled = true;
  $('#message').textContent = '';
  try {
    const body = {...Object.fromEntries(new FormData(form)), action, id:current?.id};
    const response = await fetch('/api', action ? {method:'POST',
      headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    rows = result;
    if (action) modal.close();
    render();
  } catch (err) {
    $(modal.open ? '#error' : '#message').textContent =
      err.message || 'Check the Python server and reload.';
  } finally {
    $('#save').disabled = $('#remove').disabled = false;
  }
}
$('#add').onclick = () => editor(null);
$('#cancel').onclick = () => modal.close();
form.onsubmit = event => { event.preventDefault(); sync(current ? 'edit' : 'add'); };
$('#remove').onclick = () => { if (confirm('Delete this application?')) sync('delete'); };
$('#search').oninput = $('#filter').onchange = render;
$('#dueOnly').onclick = event => {
  dueOnly = !dueOnly;
  event.currentTarget.setAttribute('aria-pressed', String(dueOnly));
  render();
};
sync();
