(function () {
  const $ = id => document.getElementById(id);
  let scope = 'upcoming';
  $('date').min = new Date().toLocaleDateString('en-CA');

  async function load() {
    try {
      const { slots } = await api('/api/tutor/slots?scope=' + scope);
      $('list').innerHTML = slots.map(s => `<li class="list-group-item d-flex justify-content-between align-items-center">
          <span><b>${fmtDate(s.date)}</b><br><small class="text-secondary">${fmtTime(s.start)} – ${fmtTime(s.end)}</small></span>
          ${s.is_booked ? '<span class="badge text-bg-secondary">Booked</span>' : `<button class="btn btn-sm btn-outline-danger" data-id="${s.id}">Delete</button>`}</li>`).join('')
        || `<li class="list-group-item text-secondary">${scope === 'upcoming' ? 'No upcoming slots. Add one above so students can book you.' : 'No past slots.'}</li>`;
    } catch (e) { toast(e.message, 'danger'); }
  }

  $('add').onclick = async () => {
    $('err').textContent = '';
    if (!$('date').value || !$('start').value || !$('end').value) { $('err').textContent = 'Choose a date, start time and end time.'; return; }
    try {
      const r = await api('/api/tutor/slots', 'POST', { date: $('date').value, start: $('start').value, end: $('end').value, repeat_weeks: Number($('repeat').value) });
      toast(r.created > 1 ? `${r.created} slots added` + (r.skipped ? `, ${r.skipped} skipped (overlap)` : '') : 'Slot added', 'success');
      load();
    } catch (e) { $('err').textContent = e.message; }
  };

  $('list').onclick = async e => {
    const id = e.target.dataset.id; if (!id) return;
    try { await api('/api/tutor/slots/' + id, 'DELETE'); toast('Slot deleted'); } catch (err) { toast(err.message, 'danger'); }
    load();
  };
  $('tabs').onclick = e => {
    if (!e.target.dataset.scope) return; scope = e.target.dataset.scope;
    document.querySelectorAll('#tabs .nav-link').forEach(b => b.classList.toggle('active', b === e.target)); load();
  };
  load();
})();
