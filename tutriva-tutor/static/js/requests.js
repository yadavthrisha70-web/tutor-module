(function () {
  const $ = id => document.getElementById(id);
  let status = 'pending';

  async function load() {
    try {
      const { bookings, counts } = await api('/api/tutor/bookings?status=' + status);
      ['pending', 'accepted', 'rejected'].forEach(k => document.querySelector(`[data-count=${k}]`).textContent = counts[k] || 0);
      $('list').innerHTML = bookings.map(b => `<div class="card tv-card mb-2"><div class="card-body d-flex flex-wrap justify-content-between gap-2 align-items-center">
        <div><b>${esc(b.student)}</b> · ${esc(b.subject)}<br>
          <small class="text-secondary">${fmtDate(b.date)}, ${fmtTime(b.start)}–${fmtTime(b.end)} · ${b.mode === 'online' ? 'Online' : 'In person'}</small>
          ${b.note ? `<br><small>“${esc(b.note)}”</small>` : ''}
          ${b.student_email ? `<br><small class="text-secondary">${esc(b.student_email)}${b.student_phone ? ' · ' + esc(b.student_phone) : ''}</small>` : ''}</div>
        <div>${b.status === 'pending'
          ? `<button class="btn btn-success btn-sm" data-a="accept" data-id="${b.id}">Accept</button> <button class="btn btn-outline-danger btn-sm" data-a="reject" data-id="${b.id}">Reject</button>`
          : `<span class="badge text-bg-${b.status === 'accepted' ? 'success' : 'danger'}">${b.status === 'accepted' ? 'Accepted' : 'Rejected'}</span>`}</div>
      </div></div>`).join('') || `<p class="text-secondary">No ${status} requests.</p>`;
    } catch (e) { toast(e.message, 'danger'); }
  }

  $('list').onclick = async e => {
    const { a, id } = e.target.dataset; if (!a) return;
    if (a === 'reject' && !confirm('Reject this request?')) return;
    e.target.disabled = true;
    try { await api(`/api/tutor/bookings/${id}/${a}`, 'POST'); toast(a === 'accept' ? 'Request accepted' : 'Request rejected', 'success'); }
    catch (err) { toast(err.message, 'danger'); }
    load();
  };
  $('tabs').onclick = e => {
    const btn = e.target.closest('[data-status]'); if (!btn) return; status = btn.dataset.status;
    document.querySelectorAll('#tabs .nav-link').forEach(b => b.classList.toggle('active', b === btn)); load();
  };
  load();
})();
