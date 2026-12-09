#!/usr/bin/env bun
/**
 * Report Python terms used in prose before the page that introduces them.
 * Every occurrence is checked; code blocks, frontmatter, and navigation lines
 * are not teaching prose.
 */
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

const root = process.cwd();
const docs = join(root, 'src/content/docs');

const order = [
	'part-1/a-program-you-can-run',
	'part-1/values-and-functions',
	'part-1/collections',
	'part-1/classes-and-dataclasses',
	'part-1/tests-and-exceptions',
	'part-1/comprehensions-iterators-generators',
	'part-1/modules-and-packages',
	'part-1/decorators-and-context-managers',
	'part-1/standard-library-toolkit',
	'part-1/threads-processes-queues',
];

type Concept = { name: string; pattern: RegExp; introduced: string };

const concepts: Concept[] = [
	{ name: 'project', pattern: /\bprojects?\b/gi, introduced: 'part-1/a-program-you-can-run' },
	{ name: 'package', pattern: /\bpackages?\b/gi, introduced: 'part-1/a-program-you-can-run' },
	{ name: 'module', pattern: /\bmodules?\b/gi, introduced: 'part-1/a-program-you-can-run' },
	{ name: 'dependency', pattern: /\bdependenc(?:y|ies)\b/gi, introduced: 'part-1/a-program-you-can-run' },
	{ name: 'test', pattern: /\btests?\b/gi, introduced: 'part-1/a-program-you-can-run' },
	{ name: 'lockfile', pattern: /\blockfiles?\b/gi, introduced: 'part-1/a-program-you-can-run' },
	{ name: 'type hint', pattern: /\btype hints?\b/gi, introduced: 'part-1/a-program-you-can-run' },
	{ name: 'list', pattern: /\blists?\b/gi, introduced: 'part-1/collections' },
	{ name: 'tuple', pattern: /\btuples?\b/gi, introduced: 'part-1/collections' },
	{ name: 'dictionary', pattern: /\bdictionar(?:y|ies)\b/gi, introduced: 'part-1/collections' },
	{ name: 'set', pattern: /\bsets?\b/gi, introduced: 'part-1/collections' },
	{ name: 'dataclass', pattern: /\bdataclass(?:es)?\b/gi, introduced: 'part-1/classes-and-dataclasses' },
	{ name: 'exception', pattern: /\bexceptions?\b/gi, introduced: 'part-1/tests-and-exceptions' },
	{ name: 'traceback', pattern: /\btracebacks?\b/gi, introduced: 'part-1/tests-and-exceptions' },
	{ name: 'fixture', pattern: /\bfixtures?\b/gi, introduced: 'part-1/tests-and-exceptions' },
	{ name: 'comprehension', pattern: /\bcomprehensions?\b/gi, introduced: 'part-1/comprehensions-iterators-generators' },
	{ name: 'iterator', pattern: /\biterators?\b/gi, introduced: 'part-1/comprehensions-iterators-generators' },
	{ name: 'generator', pattern: /\bgenerators?\b/gi, introduced: 'part-1/comprehensions-iterators-generators' },
	{ name: 'decorator', pattern: /\bdecorators?\b/gi, introduced: 'part-1/decorators-and-context-managers' },
	{ name: 'context manager', pattern: /\bcontext managers?\b/gi, introduced: 'part-1/decorators-and-context-managers' },
	{ name: 'pathlib', pattern: /\bpathlib\b/gi, introduced: 'part-1/standard-library-toolkit' },
	{ name: 'hash', pattern: /\bhash(?:es|ing)?\b/gi, introduced: 'part-1/standard-library-toolkit' },
	{ name: 'thread', pattern: /\bthreads?\b/gi, introduced: 'part-1/threads-processes-queues' },
	{ name: 'GIL', pattern: /\bGIL\b/g, introduced: 'part-1/threads-processes-queues' },
	{ name: 'lock', pattern: /(?<!\.)\blocks?\b/gi, introduced: 'part-1/threads-processes-queues' },
	{ name: 'queue', pattern: /\bqueues?\b/gi, introduced: 'part-1/threads-processes-queues' },
];

const sources = new Map<string, string[]>();
for (const slug of order) {
	try {
		sources.set(slug, (await readFile(join(docs, `${slug}.md`), 'utf8')).split(/\r?\n/));
	} catch {
		// A missing page is reported by the build and the link checker.
	}
}

const findings: string[] = [];

for (const [fileIndex, slug] of order.entries()) {
	const lines = sources.get(slug);
	if (!lines) continue;

	let inFrontmatter = false;
	let frontmatterDone = false;
	let inFence = false;

	for (const [lineIndex, line] of lines.entries()) {
		if (!frontmatterDone && lineIndex === 0 && line.trim() === '---') {
			inFrontmatter = true;
			continue;
		}
		if (inFrontmatter) {
			if (line.trim() === '---') {
				inFrontmatter = false;
				frontmatterDone = true;
			}
			continue;
		}
		if (!frontmatterDone) frontmatterDone = true;

		if (/^\s*(?:```|~~~)/.test(line)) {
			inFence = !inFence;
			continue;
		}
		if (inFence) continue;
		if (/^\s*Next[,:]/.test(line)) continue;
		if (/^\s*<!--/.test(line)) continue;

		for (const concept of concepts) {
			const introIndex = order.indexOf(concept.introduced);
			if (fileIndex >= introIndex) continue;
			concept.pattern.lastIndex = 0;
			for (const match of line.matchAll(concept.pattern)) {
				findings.push(
					`${slug}:${lineIndex + 1}  ${concept.name}  used before ${concept.introduced}  (${match[0]})`,
				);
			}
		}
	}
}

if (findings.length > 0) {
	for (const finding of findings) console.error(finding);
	console.error(`\n${findings.length} concept-order problem(s).`);
	process.exit(1);
}

console.log(`All concept occurrences are introduced by their page (${order.length} pages).`);
