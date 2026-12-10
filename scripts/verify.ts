#!/usr/bin/env bun
/**
 * Verify that every marked code block is copied from the reference app.
 *
 * A marker sits directly above a fenced block:
 *
 *   <!-- verify: src/domain.rs -->
 *   <!-- verify: auth:src/auth.rs -->
 *   ```rust title="src/domain.rs"
 *   ...
 *   ```
 *
 * The block must appear in `reference/todo-web/<path>`, in order. A lone `...`
 * line separates regions that must appear in order but may be non-contiguous.
 * Blocks that intentionally show code that is not in the final app use:
 *
 *   <!-- no-verify: reason -->
 */
import { readdir, readFile } from 'node:fs/promises';
import { join, relative } from 'node:path';

const root = process.cwd();
const docsDir = join(root, 'src/content/docs');
const sourceDir = join(root, 'reference/checkpoints/source');
const sourceMapPath = join(sourceDir, 'map.json');

type SourceEntry = { snapshot: string; checkpoint?: string | null };
const sourceMap: Record<string, SourceEntry> = JSON.parse(
	await readFile(sourceMapPath, 'utf8').catch(() => '{}')
);

type Finding = { file: string; line: number; message: string };

const findings: Finding[] = [];
let checked = 0;

async function walk(dir: string): Promise<string[]> {
	const entries = await readdir(dir, { withFileTypes: true });
	const files: string[] = [];
	for (const entry of entries) {
		const full = join(dir, entry.name);
		if (entry.isDirectory()) files.push(...(await walk(full)));
		else if (/\.(?:md|mdx)$/.test(entry.name)) files.push(full);
	}
	return files.sort();
}

function normalize(text: string): string {
	return text
		.split(/\r?\n/)
		.map((line) => line.trimEnd())
		.join('\n')
		.trim();
}

async function referenceText(
	path: string,
	page: string
): Promise<{ text: string; label: string } | null> {
	if (path.startsWith('repo:')) {
		const file = path.slice('repo:'.length);
		try {
			return {
				text: normalize(await readFile(join(root, file), 'utf8')),
				label: `repo:${file}`,
			};
		} catch {
			return null;
		}
	}
	const entry = sourceMap[page];
	if (!entry) return null;
	const file = join(sourceDir, entry.snapshot, path);
	try {
		return {
			text: normalize(await readFile(file, 'utf8')),
			label: `reference/checkpoints/source/${entry.snapshot}/${path}`,
		};
	} catch {
		return null;
	}
}

/**
 * Compare code by its tokens, not its layout. Whitespace outside string
 * literals is ignored; whitespace inside a string is part of the value.
 */
function signature(text: string): string {
	let out = '';
	let quote: string | null = null;
	let escaped = false;

	for (const char of text) {
		if (quote) {
			out += char;
			if (escaped) escaped = false;
			else if (char === '\\') escaped = true;
			else if (char === quote) quote = null;
			continue;
		}
		if (char === '"' || char === "'") {
			quote = char;
			out += char;
			continue;
		}
		if (/\s/.test(char)) continue;
		out += char;
	}

	return out;
}

/** Check one or more block segments appear in order in the source. */
function appearsInOrder(source: string, block: string): boolean {
	const segments = block.split(/\r?\n/).reduce<string[]>((acc, raw) => {
		if (raw.trim() === '...') acc.push('');
		else if (acc.length === 0) acc.push(raw);
		else acc[acc.length - 1] += `\n${raw}`;
		return acc;
	}, []);
	const wanted = segments.map(signature).filter(Boolean);
	const haystack = signature(source);
	let cursor = 0;
	for (const segment of wanted) {
		const at = haystack.indexOf(segment, cursor);
		if (at === -1) return false;
		cursor = at + segment.length;
	}
	return true;
}

for (const file of await walk(docsDir)) {
	const label = relative(root, file);
	const lines = (await readFile(file, 'utf8')).split(/\r?\n/);

	const page = relative(docsDir, file).replace(/\.(?:md|mdx)$/, '');

	for (let i = 0; i < lines.length; i++) {
		const marker = /^\s*<!--\s*(verify|no-verify):\s*(.*?)\s*-->\s*$/.exec(lines[i] ?? '');
		if (!marker) continue;

		const [, kind, path] = marker;
		const lineNo = i + 1;

		let start = i + 1;
		while (start < lines.length && !lines[start]?.trim()) start++;
		if (!lines[start]?.trim().startsWith('```')) {
			findings.push({ file: label, line: lineNo, message: 'marker must sit above a fenced block' });
			continue;
		}

		if (kind === 'no-verify') continue;

		let end = start + 1;
		while (end < lines.length && !lines[end]?.trim().startsWith('```')) end++;
		if (end >= lines.length) {
			findings.push({ file: label, line: lineNo, message: 'code fence is never closed' });
			continue;
		}

		const block = normalize(lines.slice(start + 1, end).join('\n'));
		const source = await referenceText(path ?? '', page);
		if (source === null) {
			findings.push({
				file: label,
				line: lineNo,
				message: `checkpoint source not found: ${path} (page ${page}); run bun run source-checkpoints:build`,
			});
			continue;
		}

		checked++;
		if (!appearsInOrder(source.text, block)) {
			findings.push({
				file: label,
				line: lineNo,
				message: `block does not match ${source.label}`,
			});
		}
	}
}

for (const finding of findings) {
	console.error(`${finding.file}:${finding.line}  ${finding.message}`);
}
console.log(`\n${checked} code block(s) checked: ${findings.length} problem(s).`);
if (findings.length > 0) process.exit(1);
