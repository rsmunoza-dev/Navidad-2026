(() => {
  const indicator = document.getElementById('sync-status');
  let current = null;
  let pending = null;
  let sending = false;
  let connected = false;

  function status(text) {
    indicator.textContent = text;
    indicator.title = text;
  }

  async function send() {
    if (sending || pending === null || !connected) return;
    sending = true;
    while (pending !== null && connected) {
      const slide = pending;
      pending = null;
      try {
        const response = await fetch('/sync/slide', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ slide }),
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        status('Músicos sincronizados');
      } catch (error) {
        pending = current;
        status(`Error de sincronización: ${error.message}. Esperando reconexión.`);
        setTimeout(send, 2000);
        break;
      }
    }
    sending = false;
  }

  window.publishMusicianSlide = slide => {
    current = slide;
    pending = slide;
    send();
  };
  const events = new EventSource('/sync/events');
  events.onopen = () => {
    connected = true;
    status('Conectado; enviando diapositiva');
    pending = current;
    send();
  };
  events.onerror = () => {
    connected = false;
    status('Sin conexión con los músicos; intentando reconectar');
  };
})();
