(async function () {
  const $ = id => document.getElementById(id);
  let subjects = [], quals = [];

  // ---- Leaflet map
  const map = L.map('map').setView([20.5937, 78.9629], 4);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; OpenStreetMap contributors' }).addTo(map);
  let marker = null, circle = null;
  const radius = () => Math.min(100, Math.max(1, Number($('radius_km').value) || 5));

  function setPoint(lat, lng, zoom) {
    if (!marker) {
      marker = L.marker([lat, lng], { draggable: true }).addTo(map);
      circle = L.circle([lat, lng], { radius: radius() * 1000, color: '#1d3b34' }).addTo(map);
      marker.on('dragend', () => { const p = marker.getLatLng(); setPoint(p.lat, p.lng); });
    } else { marker.setLatLng([lat, lng]); circle.setLatLng([lat, lng]); }
    $('latitude').value = lat.toFixed(6); $('longitude').value = lng.toFixed(6);
    if (zoom) map.setView([lat, lng], zoom);
  }
  map.on('click', e => setPoint(e.latlng.lat, e.latlng.lng));
  $('radius_km').addEventListener('input', () => circle && circle.setRadius(radius() * 1000));

  $('locBtn').onclick = () => {
    if (!navigator.geolocation) return toast('Your browser cannot share location.', 'danger');
    navigator.geolocation.getCurrentPosition(p => setPoint(p.coords.latitude, p.coords.longitude, 13),
      () => toast('Could not get your location. Click the map instead.', 'danger'));
  };
  $('searchBtn').onclick = async () => {
    const q = $('placeSearch').value.trim(); if (!q) return;
    try {
      const r = await fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + encodeURIComponent(q));
      const [hit] = await r.json();
      if (!hit) return toast('No place found. Try a different name.', 'danger');
      setPoint(parseFloat(hit.lat), parseFloat(hit.lon), 13);
    } catch { toast('Place search is unavailable. Click the map instead.', 'danger'); }
  };

  // ---- mode toggle
  const mode = () => document.querySelector('input[name=mode]:checked').value;
  function syncMode() {
    const show = mode() !== 'online';
    $('areaCard').hidden = !show;
    if (show) setTimeout(() => map.invalidateSize(), 50);
  }
  document.querySelectorAll('input[name=mode]').forEach(r => r.addEventListener('change', syncMode));

  // ---- subjects & qualifications
  function render() {
    $('subjects').innerHTML = subjects.map((s, i) =>
      `<span class="chip">${esc(s.subject)} · ${esc(s.level)}<button type="button" data-s="${i}" aria-label="Remove ${esc(s.subject)}">×</button></span>`).join('')
      || '<span class="text-secondary">No subjects yet.</span>';
    $('quals').innerHTML = quals.map((q, i) =>
      `<li class="list-group-item d-flex justify-content-between align-items-center px-0"><span><b>${esc(q.degree)}</b><br><small class="text-secondary">${esc(q.institution)}${q.year ? ', ' + esc(q.year) : ''}</small></span>
       <button type="button" class="btn btn-sm btn-outline-danger" data-q="${i}">Remove</button></li>`).join('')
      || '<li class="list-group-item px-0 text-secondary">No qualifications yet.</li>';
  }
  $('addSub').onclick = () => {
    const name = $('sub').value.trim(); if (!name) { $('err-subjects').textContent = 'Enter a subject name.'; return; }
    if (subjects.some(s => s.subject.toLowerCase() === name.toLowerCase() && s.level === $('lvl').value)) { $('err-subjects').textContent = 'You already added this subject and level.'; return; }
    $('err-subjects').textContent = ''; subjects.push({ subject: name, level: $('lvl').value }); $('sub').value = ''; render();
  };
  $('addQ').onclick = () => {
    const degree = $('deg').value.trim(), institution = $('inst').value.trim();
    if (!degree || !institution) { $('err-qualifications').textContent = 'Enter the degree and the institution.'; return; }
    $('err-qualifications').textContent = ''; quals.push({ degree, institution, year: $('yr').value }); $('deg').value = $('inst').value = $('yr').value = ''; render();
  };
  $('subjects').onclick = e => { const i = e.target.dataset.s; if (i !== undefined) { subjects.splice(i, 1); render(); } };
  $('quals').onclick = e => { const i = e.target.dataset.q; if (i !== undefined) { quals.splice(i, 1); render(); } };

  // ---- load
  try {
    const p = await api('/api/tutor/profile');
    $('bio').value = p.bio || ''; $('experience_years').value = p.experience_years ?? ''; $('hourly_fee').value = p.hourly_fee ?? '';
    $('area_name').value = p.area_name || ''; $('radius_km').value = p.radius_km || 5;
    document.getElementById('m-' + (p.teaching_mode || 'online')).checked = true;
    subjects = p.subjects || []; quals = p.qualifications || [];
    if (p.latitude != null) setPoint(p.latitude, p.longitude, 12);
  } catch (e) { toast(e.message, 'danger'); }
  render(); syncMode();

  // ---- save
  $('save').onclick = async () => {
    document.querySelectorAll('[id^=err-]').forEach(el => { if (!['err-subjects', 'err-qualifications'].includes(el.id)) el.textContent = ''; });
    $('save').disabled = true;
    try {
      await api('/api/tutor/profile', 'PUT', {
        bio: $('bio').value, experience_years: $('experience_years').value, hourly_fee: $('hourly_fee').value,
        teaching_mode: mode(), area_name: $('area_name').value, latitude: $('latitude').value || null,
        longitude: $('longitude').value || null, radius_km: $('radius_km').value, subjects, qualifications: quals,
      });
      toast('Profile saved', 'success');
    } catch (e) {
      Object.entries(e.fields || {}).forEach(([k, v]) => { const el = $('err-' + k); if (el) el.textContent = v; });
      toast(e.message, 'danger');
    } finally { $('save').disabled = false; }
  };
})();
