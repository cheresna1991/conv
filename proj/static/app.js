const $ = id => document.getElementById(id);
let model = null;

document.querySelectorAll('.tabs button').forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll('.tabs button').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    $(btn.dataset.tab).classList.add('active');
  };
});

$('cfile').onchange = async () => {
  const file = $('cfile').files[0];
  const sel = $('target');
  if (!file) {
    sel.disabled = true;
    return;
  }

  const fd = new FormData();
  fd.append('file', file);

  const res = await fetch('/formats', { method: 'POST', body: fd });
  const { targets } = await res.json();

  sel.innerHTML = '';

  if (!targets.length) {
    sel.innerHTML = '<option>Формат не поддерживается</option>';
    sel.disabled = true;
    $('cout').textContent = 'Для этого файла конвертация недоступна.';
    return;
  }

  targets.forEach(t => {
    const o = document.createElement('option');
    o.value = t;
    o.textContent = '→ ' + t.toUpperCase();
    sel.appendChild(o);
  });

  sel.disabled = false;
  $('cout').textContent = 'Доступно: ' + targets.join(', ');
};

$('do-convert').onclick = async () => {
  const file = $('cfile').files[0];
  if (!file) return;

  const fd = new FormData();
  fd.append('file', file);
  fd.append('target', $('target').value);

  const res = await fetch('/convert', { method: 'POST', body: fd });

  if (!res.ok) {
    $('cout').textContent = 'Ошибка: ' + await res.text();
    return;
  }

  const blob = await res.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = file.name.replace(/\.[^.]+$/, '') + '.' + $('target').value;
  a.click();
  $('cout').textContent = 'Готово: ' + a.download;
};

$('parse').onclick = async () => {
  const file = $('rfile').files[0];
  if (!file) return;

  const fd = new FormData();
  fd.append('file', file);

  const res = await fetch('/parse', { method: 'POST', body: fd });
  model = await res.json();

  $('steps').textContent = model.steps
    .map(s => `${s.id} [${s.type}] ${s.name} ${s.sla || ''} ${s.actor || ''}`)
    .join('\n');
};

document.querySelectorAll('[data-gen]').forEach(btn => {
  btn.onclick = async () => {
    if (!model) return alert('Сначала разбери файл');

    const res = await fetch('/generate/' + btn.dataset.gen, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(model)
    });

    if (btn.dataset.gen === 'bpmn') {
      const blob = await res.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'process.bpmn';
      a.click();
      $('rout').textContent = await blob.text();
    } else {
      $('rout').textContent = JSON.stringify(await res.json(), null, 2);
    }
  };
});