const $ = (s) => document.querySelector(s);
let page = 1, pages = 1, query = '', request = 0;
function node(tag, text, className) { const el = document.createElement(tag); el.textContent = text; if (className) el.className = className; return el; }
async function get(url) { const response = await fetch(url); if (!response.ok) throw new Error('Request failed'); return response.json(); }
async function showResults() {
  const current = ++request;
  $('#detail').hidden = true; $('#listing').hidden = false;
  $('#summary').textContent = 'Loading…';
  try {
    const data = await get('/api/search?' + new URLSearchParams({q: query, page}));
    if (current !== request) return;
    page = data.page; pages = data.pages;
    $('#summary').textContent = `${data.total} ${data.total === 1 ? 'dream' : 'dreams'} found`;
    const list = $('#results'); list.replaceChildren();
    for (const item of data.results) {
      const card = node('article', '', 'card');
      const button = node('button', item.title || `Untitled · ${item.id.replace('dream_id_', '#')}`, 'dream-link');
      button.type = 'button'; button.addEventListener('click', () => showDream(item.id));
      card.append(button, node('p', [item.id.replace('dream_id_', '#'), item.date || 'Date unknown'].join(' · '), 'meta'), node('p', item.excerpt || 'No text available.', 'excerpt'));
      list.append(card);
    }
    $('#page').textContent = `Page ${page} of ${pages}`;
    $('#prev').disabled = page <= 1; $('#next').disabled = page >= pages;
  } catch (_) { if (current === request) $('#summary').textContent = 'Could not load dreams. Please try again.'; }
}
async function showDream(id) {
  const current = ++request; $('#listing').hidden = true; $('#detail').hidden = false;
  const article = $('#dream'); article.replaceChildren(node('p', 'Loading…'));
  try {
    const d = await get('/api/dream?' + new URLSearchParams({id})); if (current !== request) return;
    article.replaceChildren(node('h2', d.title || `Untitled · ${d.record_id.replace('dream_id_', '#')}`), node('p', `${d.record_id.replace('dream_id_', '#')} · ${d.date || d.date_text || 'Date unknown'}`, 'meta'), node('p', `Content status: ${d.content_status || 'unknown'}`, 'meta'));
    article.append(node('p', d.content || 'No text available.', 'body'));
    if (d.additional_author_text) article.append(node('h3', 'Additional author text'), node('p', d.additional_author_text, 'body'));
    if (d.notes) article.append(node('h3', 'Notes'), node('p', d.notes, 'body'));
    if (d.source_url && /^https?:\/\//i.test(d.source_url)) { const a = node('a', 'Original source'); a.href = d.source_url; a.rel = 'noopener noreferrer'; article.append(a); }
    window.scrollTo(0, 0);
  } catch (_) { if (current === request) article.replaceChildren(node('p', 'Could not load this dream. Please go back and try again.')); }
}
$('#search').addEventListener('submit', (e) => { e.preventDefault(); query = $('#query').value.trim(); page = 1; showResults(); });
$('#prev').addEventListener('click', () => { page--; showResults(); window.scrollTo(0, 0); });
$('#next').addEventListener('click', () => { page++; showResults(); window.scrollTo(0, 0); });
$('#back').addEventListener('click', showResults);
showResults();
