(() => {
  const content = document.getElementById('content');
  const status = document.getElementById('status');
  const sectionSlides = ['s2', 's12', 's23', 's33', 's44', 's49'];
  const blackSlides = ['s3', 's13', 's24', 's34', 's45', 's50'];
  const songs = [
    { ids: ['s4', 's5', 's6'], title: 'Salve Reina y Madre' },
    { ids: ['s7', 's8', 's9', 's10', 's11'], title: 'Vamos, pastores, vamos' },
    { ids: ['s14', 's15', 's16'], title: 'Mi Burrito Sabanero' },
    { ids: ['s17', 's18', 's19'], title: 'Zagalillos del valle' },
    { ids: ['s20', 's21', 's22'], title: 'Hacia Belén va una burra' },
    { ids: ['s28', 's29'], title: 'Campana sobre campana' },
    { ids: ['s30', 's31', 's32'], title: 'Los peces en el río' },
    { ids: ['s35', 's36'], title: 'El tamborilero' },
    { ids: ['s37', 's38', 's39', 's40'], title: 'Tutaina' },
    { ids: ['s41', 's42', 's43'], title: 'Antón Tiruriru' },
    { ids: ['s46', 's47', 's48'], title: 'A la nanita nana' },
    { ids: ['s51', 's52', 's53', 's54', 's55'], title: 'Los Reyes Magos' },
    { ids: ['s25', 's26', 's27'], title: 'Noche de paz' },
    { ids: ['s57', 's58', 's59', 's60', 's61'], title: 'Muy Colombiano' },
    { ids: ['s62', 's63', 's64'], title: 'El pescador' },
    { ids: ['s65', 's66'], title: 'Colombia tierra querida' },
    { ids: ['s67', 's68', 's69', 's70'], title: 'La Montera' },
    { ids: ['s71', 's72', 's73'], title: 'La Piragüa' },
  ];
  const decorations = [
    { title: 'Salve Reina y Madre', phrase: 'nieve fría', image: 3, alt: 'Copo de nieve' },
    { title: 'Salve Reina y Madre', phrase: 'la más bella flor', image: 4, alt: 'Flor' },
    { title: 'Vamos, pastores, vamos', phrase: 'a ver en ese niño', image: 5, alt: 'Niño Jesús' },
    { title: 'Vamos, pastores, vamos', phrase: 'vamos, pastores, vamos', image: 6, alt: 'Pastor con oveja' },
    { title: 'Mi Burrito Sabanero', phrase: 'burrito sabanero', image: 7, alt: 'Burrito' },
    { title: 'Hacia Belén va una burra', phrase: 'chocolate', image: 8, alt: 'Taza de chocolate' },
    { title: 'Hacia Belén va una burra', phrase: 'ladronzuelos', image: 9, alt: 'Ladronzuelo' },
    { title: 'Campana sobre campana', phrase: 'campana sobre campana', image: 10, alt: 'Campanas' },
    { title: 'Los peces en el río', phrase: 'la virgen se está peinando', image: 11, alt: 'La Virgen peinándose' },
    { title: 'Los peces en el río', phrase: 'los peces en el río', image: 12, alt: 'Pez' },
    { title: 'El tamborilero', phrase: 'tambor', image: 16, alt: 'Tambor' },
    { title: 'El tamborilero', phrase: 'canto de amor', image: 17, alt: 'Notas musicales' },
    { title: 'Tutaina', phrase: 'tres reyes vienen también', image: 18, alt: 'Reyes Magos' },
    { title: 'Los Reyes Magos', phrase: 'cuando los reyes vieron al niño', image: 20, alt: 'Reyes Magos' },
  ];

  function element(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (className) el.className = className;
    return el;
  }

  function normalize(text) {
    return text.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  }

  function parseGuide(markdown) {
    const sections = markdown.split(/^## /m).slice(1);
    const parts = sections.filter(part => /^\d+\./.test(part)).map(part => {
      const title = part.split('\n')[0].replace(/^\d+\.\s*/, '');
      const narration = part.match(/### Narración[^\n]*\n([\s\S]*?)(?=### Diálogo)/);
      const dialogue = part.match(/### Diálogo\n([\s\S]*?)(?=#### )/);
      const next = part.match(/^#### (.+)$/m);
      if (!narration || !dialogue || !next) throw new Error(`Guion incompleto: ${title}`);
      const lines = dialogue[1].split('\n').filter(line => /^\*\*/.test(line));
      const cast = lines.map(line => (line.match(/^\*\*(.+?):\*\*/) || [])[1]).filter(Boolean);
      const stage = part.match(/^### Escenario:\s*(.+)$/m);
      return { title, narration: narration[1].trim().split(/\n\s*\n/), dialogue: lines, cast, stage: stage?.[1], next: next[1] };
    });
    const songData = new Map();
    for (const match of markdown.matchAll(/^#### (.+)\n([\s\S]*?)(?=^#{2,4} |(?![\s\S]))/gm)) {
      const heading = match[1];
      const title = heading.split(/\s+\(/, 1)[0];
      const annotations = [...match[2].matchAll(/^([CE]):\s*(.+)$/gm)]
        .map(m => ({ label: m[1], line: normalize(m[2]) }));
      songData.set(title, { heading, annotations });
    }
    const final = sections.find(part => part.startsWith('Final conjunto'));
    if (parts.length !== 6 || !final) throw new Error('No se encontraron todas las secciones del guion');
    return { parts, songData, final };
  }

  function addCue(title) {
    const cue = element('div', undefined, 'cue');
    cue.append(element('h2', 'Siguiente canción'), element('p', title));
    content.append(cue);
  }

  function addDialogue(lines) {
    for (const line of lines) {
      const match = line.match(/^\*\*(.+?):\*\*\s*(.*)/);
      if (!match) continue;
      const p = element('p');
      p.append(element('strong', `${match[1]}: `), document.createTextNode(match[2]));
      content.append(p);
    }
  }

  function renderSection(part, isBlack) {
    content.append(element('h1', part.title));
    addCue(part.next);
    if (part.stage) content.append(element('h2', 'En escenario'), element('p', part.stage, 'cast'));
    content.append(element('h2', 'Personajes del diálogo'), element('p', part.cast.join(' · '), 'cast'));
    if (isBlack) {
      content.append(element('h2', 'Diálogo'));
      addDialogue(part.dialogue);
    } else {
      content.append(element('h2', 'Narración (Santiago)'));
      part.narration.forEach(paragraph => content.append(element('p', paragraph)));
    }
  }

  function renderSong(slide, song, guide) {
    const data = guide.songData.get(song.title);
    if (!data) throw new Error(`No se encontró la canción «${song.title}» en el guion`);
    content.append(element('h1', data.heading));
    const boxes = [...slide.querySelectorAll('.sh')];
    const box = boxes.reduce((best, candidate) =>
      candidate.querySelectorAll('.p').length > (best?.querySelectorAll('.p').length || 0) ? candidate : best, null);
    if (!box || box.querySelectorAll('.p').length < 2) throw new Error(`No se encontró la letra de ${slide.id}`);
    const lyrics = element('div', undefined, 'lyrics');
    const usedImages = new Set();
    for (const paragraph of box.querySelectorAll('.p')) {
      const text = paragraph.textContent.replace(/\u200b/g, '').trim();
      const line = element('div', undefined, 'lyric-line');
      const part = data.annotations.find(annotation => annotation.line === normalize(text));
      if (part) line.append(element('span', `${part.label}:`, 'part'));
      line.append(element('span', text || '\u00a0'));
      for (const decoration of decorations) {
        if (decoration.title !== song.title || usedImages.has(decoration.image) ||
            !normalize(text).includes(normalize(decoration.phrase))) continue;
        const img = document.createElement('img');
        img.src = `/guion/assets/imagen-${String(decoration.image).padStart(2, '0')}.png`;
        img.alt = decoration.alt;
        line.append(img);
        usedImages.add(decoration.image);
      }
      lyrics.append(line);
    }
    content.append(lyrics);
  }

  function renderFinal(guide) {
    content.append(element('h1', 'Final conjunto'));
    const lines = guide.final.split('\n').filter(line => /^\*\*/.test(line));
    addDialogue(lines);
    if (guide.final.includes('**Todos:')) content.append(element('p', 'Todos: “¡Feliz Navidad!”'));
  }

  function render(number, slides, guide) {
    if (!Number.isInteger(number) || number < 1 || number > slides.length) throw new Error('Diapositiva recibida no válida');
    const slide = slides[number - 1];
    content.replaceChildren(element('p', `Público: ${number} / ${slides.length}`, 'number'));
    const section = sectionSlides.indexOf(slide.id);
    const black = blackSlides.indexOf(slide.id);
    const song = songs.find(item => item.ids.includes(slide.id));
    if (section !== -1) renderSection(guide.parts[section], false);
    else if (black !== -1) renderSection(guide.parts[black], true);
    else if (song) renderSong(slide, song, guide);
    else if (slide.id === 's56') renderFinal(guide);
    else content.append(element('h1', 'Presentación inicial'), element('p', 'Esperando el comienzo del guion.'));
    window.scrollTo(0, 0);
  }

  async function loadText(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
    return response.text();
  }

  async function start() {
    try {
      const [html, markdown] = await Promise.all([loadText('navidad.html'), loadText('/guion/guion-y-cancionero.md')]);
      const slides = [...new DOMParser().parseFromString(html, 'text/html').querySelectorAll('#deck > .slide')];
      const guide = parseGuide(markdown);
      if (!slides.length) throw new Error('No se encontraron diapositivas');
      const events = new EventSource('/sync/events');
      events.onopen = () => { status.textContent = 'Conectado · siguiendo la presentación'; };
      events.onerror = () => { status.textContent = 'Sin conexión · intentando reconectar'; };
      events.onmessage = event => {
        try {
          const { slide } = JSON.parse(event.data);
          if (slide === null) {
            content.replaceChildren(element('p', 'Esperando a que se abra la presentación del público.'));
          } else {
            render(slide, slides, guide);
          }
        } catch (error) {
          status.textContent = `Error al mostrar la diapositiva: ${error.message}`;
        }
      };
    } catch (error) {
      status.textContent = `Error al cargar: ${error.message}`;
      content.replaceChildren(element('p', 'Comprueba que el servidor de la presentación está en marcha y vuelve a cargar la página.'));
    }
  }
  start();
})();
