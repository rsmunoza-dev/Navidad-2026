const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createServer, slideCount } = require('./serve');

test('sincroniza clientes, conserva el estado y valida las peticiones', async t => {
  const server = createServer();
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  const controllers = [];
  t.after(() => {
    controllers.forEach(controller => controller.abort());
    server.closeAllConnections();
    server.close();
  });

  async function connect() {
    const controller = new AbortController();
    controllers.push(controller);
    const response = await fetch(`${base}/sync/events`, { signal: controller.signal });
    assert.equal(response.status, 200);
    const reader = response.body.getReader();
    let buffer = '';
    return async () => {
      while (!buffer.includes('\n\n')) {
        const { value, done } = await reader.read();
        assert.equal(done, false);
        buffer += new TextDecoder().decode(value);
      }
      const end = buffer.indexOf('\n\n');
      const event = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      return JSON.parse(event.slice('data: '.length));
    };
  }

  const first = await connect();
  const second = await connect();
  assert.deepEqual(await first(), { slide: null });
  assert.deepEqual(await second(), { slide: null });
  const post = (body, headers = {}) => fetch(`${base}/sync/slide`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', ...headers }, body,
  });
  assert.equal((await post(JSON.stringify({ slide: 12 }))).status, 204);
  assert.deepEqual(await first(), { slide: 12 });
  assert.deepEqual(await second(), { slide: 12 });
  assert.equal((await post(JSON.stringify({ slide: 0 }))).status, 400);
  assert.equal((await post(JSON.stringify({ slide: slideCount + 1 }))).status, 400);
  assert.equal((await post('no es json')).status, 400);
  assert.equal((await post(JSON.stringify({ slide: 2 }), { Origin: 'http://example.org' })).status, 403);
  const late = await connect();
  assert.deepEqual(await late(), { slide: 12 });
  assert.equal((await fetch(`${base}/musicos.html`)).status, 200);
  assert.equal((await fetch(`${base}/guion/guion-y-cancionero.md`)).status, 200);
  assert.equal((await fetch(`${base}/guion/assets/imagen-03.png`)).status, 200);
});
