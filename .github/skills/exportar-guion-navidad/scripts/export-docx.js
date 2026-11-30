#!/usr/bin/env node

const fs = require('node:fs');
const path = require('node:path');
const {
  AlignmentType,
  Document,
  HeadingLevel,
  ImageRun,
  Packer,
  Paragraph,
  TextRun,
} = require('docx');

const root = path.resolve(__dirname, '../../../../');
const markdownPath = path.resolve(root, process.argv[2] || 'docs/guion/guion-y-cancionero.md');
const outputPath = path.resolve(
  root,
  process.argv[3] || markdownPath.replace(/\.md$/i, '.docx'),
);

const colors = {
  green: '285943',
  red: '9F2D2D',
  gold: 'B58A3A',
  text: '252525',
  muted: '5A665F',
};

function imageDimensions(buffer) {
  if (buffer.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))) {
    return {
      type: 'png',
      width: buffer.readUInt32BE(16),
      height: buffer.readUInt32BE(20),
    };
  }

  if (buffer[0] === 0xff && buffer[1] === 0xd8) {
    let offset = 2;
    while (offset < buffer.length) {
      if (buffer[offset] !== 0xff) {
        offset += 1;
        continue;
      }
      const marker = buffer[offset + 1];
      const length = buffer.readUInt16BE(offset + 2);
      if ([0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf].includes(marker)) {
        return {
          type: 'jpg',
          width: buffer.readUInt16BE(offset + 7),
          height: buffer.readUInt16BE(offset + 5),
        };
      }
      offset += 2 + length;
    }
  }

  throw new Error('Formato de imagen no compatible; usa PNG o JPEG.');
}

function makeImageParagraph(markdownImage) {
  const match = markdownImage.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
  if (!match) {
    throw new Error(`Referencia de imagen Markdown no válida: ${markdownImage}`);
  }
  const imagePath = path.resolve(path.dirname(markdownPath), match[2]);
  if (!fs.existsSync(imagePath)) {
    throw new Error(`No se encontró la imagen referenciada: ${imagePath}`);
  }

  const data = fs.readFileSync(imagePath);
  const { type, width, height } = imageDimensions(data);
  const maxWidth = 540;
  const maxHeight = 620;
  const scale = Math.min(maxWidth / width, maxHeight / height, 1);
  const image = new ImageRun({
    data,
    type,
    transformation: {
      width: Math.round(width * scale),
      height: Math.round(height * scale),
    },
    altText: {
      title: match[1],
      description: match[1],
      name: path.basename(imagePath),
    },
  });
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 120, after: 180 },
    children: [image],
  });
}

function inlineRuns(text) {
  const runs = [];
  const tokens = text.split(/(\*\*[^*]+\*\*|_[^_]+_)/g).filter(Boolean);
  for (const token of tokens) {
    if (token.startsWith('**') && token.endsWith('**')) {
      runs.push(new TextRun({ text: token.slice(2, -2), bold: true }));
    } else if (token.startsWith('_') && token.endsWith('_')) {
      runs.push(new TextRun({ text: token.slice(1, -1), italics: true }));
    } else {
      runs.push(new TextRun({ text: token }));
    }
  }
  return runs;
}

function makeTextParagraph(text, headingLevel) {
  const lines = text.split(/\n/);
  const runs = [];
  lines.forEach((line, index) => {
    if (index > 0) runs.push(new TextRun({ break: 1 }));
    runs.push(...inlineRuns(line));
  });

  if (headingLevel === 1) {
    return new Paragraph({
      heading: HeadingLevel.TITLE,
      alignment: AlignmentType.CENTER,
      spacing: { before: 240, after: 180 },
      border: { bottom: { color: colors.gold, style: 'single', size: 12, space: 8 } },
      children: [new TextRun({
        text: text.replace(/\*\*/g, '').replace(/_/g, ''),
        bold: true,
        color: colors.green,
        size: 48,
        font: 'Aptos Display',
      })],
    });
  }

  if (headingLevel === 2) {
    return new Paragraph({
      heading: HeadingLevel.HEADING_1,
      keepNext: true,
      spacing: { before: 360, after: 140 },
      border: { bottom: { color: colors.gold, style: 'single', size: 6, space: 5 } },
      children: [new TextRun({ text, bold: true, color: colors.red, size: 36, font: 'Aptos Display' })],
    });
  }

  if (headingLevel === 3) {
    return new Paragraph({
      heading: HeadingLevel.HEADING_2,
      keepNext: true,
      spacing: { before: 220, after: 80 },
      children: [new TextRun({ text, bold: true, color: colors.green, size: 30, font: 'Aptos Display' })],
    });
  }

  if (headingLevel) {
    return new Paragraph({
      heading: HeadingLevel.HEADING_3,
      keepNext: true,
      spacing: { before: 180, after: 80 },
      children: [new TextRun({ text, bold: true, color: colors.red, size: 26, font: 'Aptos' })],
    });
  }

  return new Paragraph({
    spacing: { before: 40, after: 100, line: 300 },
    indent: { left: 140 },
    children: runs,
  });
}

function markdownToParagraphs(markdown) {
  const paragraphs = [];
  const lines = markdown.replace(/\r\n/g, '\n').split('\n');
  let textLines = [];

  function flushText() {
    if (!textLines.length) return;
    const text = textLines.join('\n').replace(/[ \t]+$/gm, '');
    const heading = text.match(/^(#{1,6})\s+(.+)$/);
    if (heading) {
      paragraphs.push(makeTextParagraph(heading[2], heading[1].length));
    } else {
      const imagePattern = /!\[([^\]]*)\]\(([^)]+)\)/g;
      let cursor = 0;
      let match;
      while ((match = imagePattern.exec(text)) !== null) {
        const before = text.slice(cursor, match.index).trim();
        if (before) paragraphs.push(makeTextParagraph(before));
        paragraphs.push(makeImageParagraph(match[0]));
        cursor = match.index + match[0].length;
      }
      const after = text.slice(cursor).trim();
      if (after) paragraphs.push(makeTextParagraph(after));
    }
    textLines = [];
  }

  for (const line of lines) {
    if (!line.trim()) {
      flushText();
    } else {
      textLines.push(line.replace(/ {2,}$/, ''));
    }
  }
  flushText();
  return paragraphs;
}

async function main() {
  if (!fs.existsSync(markdownPath)) {
    throw new Error(`No se encontró el Markdown de entrada: ${markdownPath}`);
  }

  const markdown = fs.readFileSync(markdownPath, 'utf8');
  const paragraphs = markdownToParagraphs(markdown);
  const document = new Document({
    styles: {
      default: {
        document: {
          run: { font: 'Aptos', size: 28, color: colors.text },
          paragraph: { spacing: { line: 300, after: 100 } },
        },
      },
    },
    sections: [{
      properties: {
        page: {
          size: { width: 12240, height: 15840 },
          margin: { top: 765, right: 935, bottom: 765, left: 935 },
        },
      },
      children: paragraphs,
    }],
  });

  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  const buffer = await Packer.toBuffer(document);
  fs.writeFileSync(outputPath, buffer);
  console.log(`Documento exportado: ${path.relative(root, outputPath)}`);
}

main().catch((error) => {
  console.error(`Error al exportar el documento: ${error.message}`);
  process.exitCode = 1;
});
