const status = document.querySelector('#status');
let username = null;
let selected = null;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function api(path, body) {
  const response = await fetch('/team/api/' + path, body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Check the form and try again.');
  return data;
}

async function action(task) {
  status.textContent = 'Working…';
  try {
    await task();
    status.textContent = 'Up to date.';
  } catch (error) {
    status.textContent = error.message;
  }
}

function showTab(desk) {
  document.querySelector('#desk').hidden = !desk;
  document.querySelector('#library').hidden = desk;
  document.querySelector('#desk-tab').setAttribute('aria-pressed', String(desk));
  document.querySelector('#library-tab').setAttribute('aria-pressed', String(!desk));
}

function cards(target, guides) {
  target.replaceChildren();
  if (!guides.length) target.append(element('p', 'No guides here yet. A generated draft becomes public only after an editor checks and approves it.', 'help'));
  guides.forEach(guide => {
    const card = element('article', null, 'card');
    card.append(element('p', guide.state.replace('_', ' ') + ' · version ' + guide.version, 'eyebrow'));
    const button = element('button', guide.title, 'guide-link');
    button.type = 'button';
    button.addEventListener('click', () => action(() => openGuide(guide.id)));
    card.append(button, element('p', guide.summary), element('p', 'Prepared by ' + guide.created_by, 'help'));
    target.append(card);
  });
}

async function refresh() {
  const session = await api('session');
  username = session.username;
  document.querySelector('#login-panel').hidden = Boolean(username);
  document.querySelector('#editor-panel').hidden = !username;
  document.querySelector('#signed-in').textContent = username ? 'Signed in as ' + username : '';
  cards(document.querySelector('#published-list'), await api('guides'));
  if (username) cards(document.querySelector('#queue-list'), await api('queue'));
}

async function openGuide(id) {
  selected = await api('guides/' + id);
  const guide = selected;
  document.querySelector('#guide-panel').hidden = false;
  document.querySelector('#guide-state').textContent = guide.state.replace('_', ' ') + ' · version ' + guide.version;
  document.querySelector('#guide-title').textContent = guide.title;
  document.querySelector('#guide-summary').textContent = guide.summary;
  document.querySelector('#guide-share').href = '/team/?guide=' + encodeURIComponent(guide.id);
  document.querySelector('#claims').replaceChildren();
  guide.claims.forEach(claim => {
    const item = element('article', null, 'claim');
    item.append(element('p', claim.text));
    const source = guide.sources.find(source => source.id === claim.source_id);
    const link = element('a', 'Check source · ' + source.title);
    link.href = source.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    item.append(link);
    document.querySelector('#claims').append(item);
  });
  document.querySelector('#source-records').replaceChildren();
  guide.sources.forEach(source => {
    const item = element('details', null, 'source');
    item.append(element('summary', source.title));
    item.append(element('p', source.text), element('p', 'Accessed ' + source.accessed + ' · ' + source.permission, 'help'));
    item.append(element('p', 'Snapshot ' + source.hash.slice(0, 16), 'help'));
    document.querySelector('#source-records').append(item);
  });
  document.querySelector('#review-record').textContent = guide.reviewer ? 'Decision by ' + guide.reviewer + ': ' + guide.review_note : 'Awaiting an editor’s decision. This output is unpublished.';
  document.querySelector('#review-controls').hidden = !username;
  document.querySelector('#review').hidden = guide.state === 'published';
  document.querySelector('#source-checked').checked = false;
  document.querySelector('#review-note').value = '';
  document.querySelector('#edit-title').value = guide.title;
  document.querySelector('#edit-summary').value = guide.summary;
  const edits = document.querySelector('#edit-claims');
  edits.replaceChildren();
  guide.claims.forEach((claim, index) => {
    const label = element('label', 'Claim ' + (index + 1));
    const field = element('textarea');
    field.required = true;
    field.maxLength = 1000;
    field.value = claim.text;
    field.className = 'claim-text';
    label.append(field);
    const select = element('select');
    select.className = 'claim-source';
    select.setAttribute('aria-label', 'Source for claim ' + (index + 1));
    guide.sources.forEach(source => {
      const option = element('option', source.title);
      option.value = source.id;
      select.append(option);
    });
    select.value = claim.source_id;
    edits.append(label, select);
  });
  document.querySelector('#history').replaceChildren();
  guide.events.forEach(event => document.querySelector('#history').append(element('li', event.action + ' · ' + event.actor + ' · version ' + event.version + ' · ' + new Date(event.created_at).toLocaleString() + ' — ' + event.note)));
  document.querySelector('#guide-panel').scrollIntoView({behavior: 'smooth', block: 'start'});
}

document.querySelector('#library-tab').addEventListener('click', () => {
  showTab(false);
  document.querySelector('#guide-panel').hidden = true;
  action(refresh);
});
document.querySelector('#desk-tab').addEventListener('click', () => {
  showTab(true);
  document.querySelector('#guide-panel').hidden = true;
  action(refresh);
});
document.querySelector('#login').addEventListener('submit', event => {
  event.preventDefault();
  action(async () => {
    await api('login', {username: document.querySelector('#username').value, password: document.querySelector('#password').value});
    document.querySelector('#password').value = '';
    await refresh();
  });
});
document.querySelector('#logout').addEventListener('click', () => action(async () => {
  await api('logout', {});
  document.querySelector('#guide-panel').hidden = true;
  await refresh();
}));
document.querySelector('#generate').addEventListener('submit', event => {
  event.preventDefault();
  const button = event.target.querySelector('button');
  if (button.disabled) return;
  button.disabled = true;
  action(async () => {
    try {
      const guide = await api('drafts', {prompt: document.querySelector('#prompt').value});
      await refresh();
      await openGuide(guide.id);
    } finally { button.disabled = false; }
  });
});
document.querySelector('#review').addEventListener('submit', event => {
  event.preventDefault();
  action(async () => {
    const id = selected.id;
    await api('guides/' + id + '/review', {version: selected.version, decision: event.submitter.value, note: document.querySelector('#review-note').value, current_sources_checked: document.querySelector('#source-checked').checked});
    await refresh();
    await openGuide(id);
  });
});
document.querySelector('#revision').addEventListener('submit', event => {
  event.preventDefault();
  action(async () => {
    const fields = Array.from(document.querySelectorAll('.claim-text'));
    const sourceFields = Array.from(document.querySelectorAll('.claim-source'));
    const id = selected.id;
    await api('guides/' + id + '/revision', {version: selected.version, title: document.querySelector('#edit-title').value, summary: document.querySelector('#edit-summary').value, claims: fields.map((field, i) => ({text: field.value, source_id: sourceFields[i].value}))});
    await refresh();
    await openGuide(id);
  });
});
action(async () => {
  await refresh();
  const id = new URLSearchParams(location.search).get('guide');
  if (id) await openGuide(id);
});
