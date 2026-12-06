import { readdir, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';

function validatePath(path) {
  if (!/^[\x20-\x7e]+$/.test(path) || path.startsWith('/') || path.split('/').includes('..')) {
    throw new Error(`Unsafe archive path: ${path}`);
  }
}

async function collect(sourceDir, directory = '') {
  const entries = await readdir(join(sourceDir, directory), { withFileTypes: true });
  entries.sort((left, right) => (left.name < right.name ? -1 : left.name > right.name ? 1 : 0));
  const result = [];
  for (const entry of entries) {
    const path = directory ? `${directory}/${entry.name}` : entry.name;
    validatePath(path);
    if (entry.isSymbolicLink()) {
      throw new Error(`Archive symlink is not allowed: ${path}`);
    }
    if (entry.isDirectory()) {
      result.push({ path: `${path}/`, directory: true, data: Buffer.alloc(0) });
      result.push(...await collect(sourceDir, path));
    } else if (entry.isFile()) {
      result.push({ path, directory: false, data: await readFile(join(sourceDir, path)) });
    } else {
      throw new Error(`Unsupported archive entry: ${path}`);
    }
  }
  return result;
}

function writeText(header, value, offset, length) {
  if (Buffer.byteLength(value) > length) {
    throw new Error(`USTAR field is too long: ${value}`);
  }
  header.write(value, offset, length, 'utf8');
}

function writeOctal(header, value, offset, length) {
  const text = value.toString(8).padStart(length - 1, '0');
  writeText(header, text, offset, length - 1);
}

function splitPath(path) {
  if (Buffer.byteLength(path) <= 100) {
    return { name: path, prefix: '' };
  }
  const trailingSlash = path.endsWith('/') ? '/' : '';
  const clean = path.endsWith('/') ? path.slice(0, -1) : path;
  for (let index = clean.length - 1; index > 0; index -= 1) {
    if (clean[index] !== '/') continue;
    const name = `${clean.slice(index + 1)}${trailingSlash}`;
    const prefix = clean.slice(0, index);
    if (Buffer.byteLength(name) <= 100 && Buffer.byteLength(prefix) <= 155) {
      return { name, prefix };
    }
  }
  throw new Error(`Path is not representable in USTAR: ${path}`);
}

function headerFor(entry) {
  const header = Buffer.alloc(512);
  const { name, prefix } = splitPath(entry.path);
  writeText(header, name, 0, 100);
  writeOctal(header, entry.directory ? 0o755 : 0o644, 100, 8);
  writeOctal(header, 0, 108, 8);
  writeOctal(header, 0, 116, 8);
  writeOctal(header, entry.directory ? 0 : entry.data.length, 124, 12);
  writeOctal(header, 0, 136, 12);
  header.fill(0x20, 148, 156);
  header[156] = entry.directory ? 0x35 : 0x30;
  writeText(header, 'ustar', 257, 5);
  writeText(header, '00', 263, 2);
  writeText(header, prefix, 345, 155);
  const checksum = header.reduce((sum, byte) => sum + byte, 0);
  header.write(`${checksum.toString(8).padStart(6, '0')}\0 `, 148, 8, 'ascii');
  return header;
}

export async function createDeterministicTarGz({ sourceDir, prefix }) {
  validatePath(prefix);
  const entries = await collect(sourceDir);
  const chunks = [];
  for (const entry of [
    { path: `${prefix}/`, directory: true, data: Buffer.alloc(0) },
    ...entries.map((item) => ({ ...item, path: `${prefix}/${item.path}` })),
  ]) {
    chunks.push(headerFor(entry));
    if (!entry.directory) {
      chunks.push(entry.data);
      const remainder = entry.data.length % 512;
      if (remainder !== 0) chunks.push(Buffer.alloc(512 - remainder));
    }
  }
  chunks.push(Buffer.alloc(1024));
  const archive = gzipSync(Buffer.concat(chunks), { level: 9 });
  archive.writeUInt32LE(0, 4);
  archive[9] = 3;
  return archive;
}
