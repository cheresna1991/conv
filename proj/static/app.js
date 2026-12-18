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

  sel.innerHTML = '';
  if (!file) {
    sel.disabled = true;
    return;
  }

  const fd = new FormData();
  fd.append('file', file);

  const res = await fetch('/formats', { method: 'POST', body: fd });
  const data = await res.json();

  if (data.targets.length === 0) {
    sel.innerHTML = '<option>нельзя</option>';
    sel.disabled = true;
    $('cout').textContent = 'этот файл не конвертирую';
    return;
  }

  for (const t of data.targets) {
    const opt = document.createElement('option');
    opt.value = t;
    opt.textContent = '→ ' + t.toUpperCase();
    sel.appendChild(opt);
  }

  sel.disabled = false;
  $('cout').textContent = data.targets.join(', ');
};

$('do-convert').onclick = async () => {
  const file = $('cfile').files[0];
  if (!file) return;

  const fd = new FormData();
  fd.append('file', file);
  fd.append('target', $('target').value);

  const res = await fetch('/convert', { method: 'POST', body: fd });

  if (!res.ok) {
    $('cout').textContent = 'ошибка: ' + await res.text();
    return;
  }

  const blob = await res.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = file.name.replace(/\.[^.]+$/, '') + '.' + $('target').value;
  a.click();

  $('cout').textContent = 'готово';
};

$('parse').onclick = async () => {
  const file = $('rfile').files[0];
  if (!file) return;

  const fd = new FormData();
  fd.append('file', file);

  const res = await fetch('/parse', { method: 'POST', body: fd });
  model = await res.json();

  let text = '';
  for (const s of model.steps) {
    text += `${s.id} [${s.type}] ${s.name} ${s.sla || ''} ${s.actor || ''}\n`;
  }
  $('steps').textContent = text;
};

document.querySelectorAll('[data-gen]').forEach(btn => {
  btn.onclick = async () => {
    if (!model) {
      alert('сначала разбери файл');
      return;
    }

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
      const data = await res.json();
      $('rout').textContent = JSON.stringify(data, null, 2);
    }
  };
});