const assert = require('node:assert/strict');
const fs = require('node:fs');

const note = fs.readFileSync('delivery-test.md', 'utf8');
assert.match(note, /^# Brainworks\.io\r?\n/);
assert.match(note, /^Test commit for automatic delivery to `master` in `brainworks-io\/brainworks\.io`\.$/m, 'Unexpected delivery target');
