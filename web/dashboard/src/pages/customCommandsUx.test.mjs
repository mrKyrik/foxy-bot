import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import pagesTr from '../i18n/locales/tr/pages.js';
import pagesEn from '../i18n/locales/en/pages.js';
import pagesDe from '../i18n/locales/de/pages.js';
import pagesFr from '../i18n/locales/fr/pages.js';
import pagesEs from '../i18n/locales/es/pages.js';
import {
  TEMPLATE_VARIABLES,
  SAMPLE_TEMPLATE_VALUES,
  substituteTemplateVariables,
  sanitiseForPreview,
  renderPreviewText,
} from './customCommandVariables.js';

const here = dirname(fileURLToPath(import.meta.url));
const pageSource = readFileSync(join(here, 'CustomCommandsPage.jsx'), 'utf8');
const LOCALES = { tr: pagesTr, en: pagesEn, de: pagesDe, fr: pagesFr, es: pagesEs };

const KEYS = [
  'explainer_title', 'explainer_what', 'explainer_example_label', 'explainer_where',
  'label_trigger', 'hint_trigger', 'label_response', 'hint_response', 'char_count',
  'label_cooldown', 'hint_cooldown', 'label_scope', 'hint_scope', 'label_role',
  'hint_role', 'hint_embed', 'variables_title', 'variables_body',
  'variables_unknown', 'variables_mentions', 'variables_insert_aria',
  'var_user_desc', 'var_username_desc', 'var_server_desc', 'var_channel_desc',
  'var_args_desc', 'preview_sample_note', 'preview_title',
  'preview_empty', 'empty_template_button', 'example_trigger', 'example_response',
  'warn_duplicate', 'err_trigger_empty', 'err_trigger_too_long',
  'err_trigger_bad_chars', 'err_trigger_reserved', 'err_response_empty',
  'err_response_too_long', 'err_cooldown_range', 'err_save_collision',
  'err_save_role', 'err_save_not_found',
].map((k) => `pages.customcmd.${k}`);

test('comprehension keys exist in all five locales with placeholder parity', () => {
  const ph = (s) => [...String(s).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
  for (const [loc, bundle] of Object.entries(LOCALES)) {
    for (const key of KEYS) {
      assert.ok(typeof bundle[key] === 'string' && bundle[key].length > 0, `${loc}: ${key}`);
      assert.notEqual(bundle[key], key, `${loc}: ${key}`);
      assert.deepEqual(ph(bundle[key]), ph(pagesEn[key]), `${loc}: ${key} placeholders`);
    }
  }
});

test('page shows header explainer, variable cheat-sheet and live preview', () => {
  for (const token of [
    'pages.customcmd.explainer_title',
    'pages.customcmd.explainer_where',
    'pages.customcmd.variables_title',
    'pages.customcmd.variables_body',
    'pages.customcmd.variables_unknown',
    'pages.customcmd.preview_title',
    'pages.customcmd.preview_sample_note',
    'pages.customcmd.preview_empty',
    'aria-live="polite"',
    'renderPreviewText',
  ]) {
    assert.ok(pageSource.includes(token), token);
  }
  // The bot NOW substitutes variables (core/custom_commands.py
  // TEMPLATE_VARIABLES + main.py render path), so the page must not
  // claim the old no-variables behaviour.
  assert.doesNotMatch(pageSource, /no_placeholders/);
  assert.doesNotMatch(pageSource, /NO placeholder\/variable/);
  assert.match(pageSource, /TEMPLATE_VARIABLES/);
});

test('every field has a human label and a one-line hint', () => {
  for (const [id, labelKey, hintKey] of [
    ['customcmd-trigger', 'label_trigger', 'hint_trigger'],
    ['customcmd-response', 'label_response', 'hint_response'],
    ['customcmd-cooldown', 'label_cooldown', 'hint_cooldown'],
    ['customcmd-scope', 'label_scope', 'hint_scope'],
    ['customcmd-role', 'label_role', 'hint_role'],
  ]) {
    assert.match(pageSource, new RegExp(`htmlFor="${id}"`), id);
    assert.match(pageSource, new RegExp(`id="${id}"`), id);
    assert.ok(pageSource.includes(`pages.customcmd.${labelKey}`), labelKey);
    assert.ok(pageSource.includes(`pages.customcmd.${hintKey}`), hintKey);
  }
  assert.ok(pageSource.includes('pages.customcmd.hint_embed'));
});

test('empty state offers a worked-example template that fills the form', () => {
  assert.ok(pageSource.includes('pages.customcmd.empty_template_button'));
  assert.match(pageSource, /const fillExampleTemplate = \(\) =>/);
  assert.match(pageSource, /example_trigger/);
  assert.match(pageSource, /example_response/);
  assert.match(pageSource, /onClick=\{fillExampleTemplate\}/);
});

test('inline validation mirrors bot validators and duplicate warns before submit', () => {
  assert.match(pageSource, /MAX_TRIGGER_CHARS = 32/);
  assert.match(pageSource, /MAX_RESPONSE_CHARS = 2000/);
  assert.match(pageSource, /MAX_COOLDOWN_SECONDS = 86400/);
  assert.match(pageSource, /RESERVED_TRIGGERS = new Set\(\['ozelkomut', 'özelkomut', 'customcommand', 'customcommands'\]\)/);
  assert.ok(pageSource.includes('isDuplicate'));
  assert.ok(pageSource.includes('pages.customcmd.warn_duplicate'));
  assert.ok(pageSource.includes('err_trigger_${triggerReason}'));
});

test('save errors are humanized from API codes, never raw backend detail', () => {
  assert.match(pageSource, /function humanizeSaveError/);
  assert.ok(pageSource.includes('Invalid trigger'), 'maps Invalid trigger detail codes');
  assert.ok(pageSource.includes('err_save_collision'));
  assert.ok(pageSource.includes('err_save_role'));
  assert.ok(pageSource.includes('err_save_not_found'));
  assert.ok(pageSource.includes('setFormError(humanizeSaveError(error, t))'));
  // The raw detail must not be rendered as the save error.
  assert.doesNotMatch(pageSource, /setFormError\(getRequestError\(error, t\('pages\.customcmd\.save_error'\)\)\)/);
});

test('variable chips are real click-to-insert for the implemented set only', () => {
  assert.deepEqual(TEMPLATE_VARIABLES, ['user', 'username', 'server', 'channel', 'args']);
  assert.match(pageSource, /const insertTemplateVariable = \(name\) =>/);
  assert.ok(pageSource.includes('onClick={() => insertTemplateVariable(name)}'));
  assert.ok(pageSource.includes("document.getElementById('customcmd-response')?.focus()"));
  assert.ok(pageSource.includes('pages.customcmd.variables_insert_aria'));
  assert.ok(pageSource.includes('disabled={!canWrite}'));
  for (const name of TEMPLATE_VARIABLES) {
    assert.ok(pageSource.includes(`var_${'${name}'}_desc`) || pageSource.includes('var_${name}_desc'), name);
  }
});

test('preview parity with bot render: substitute samples, sanitise, cap', () => {
  // Same inputs/expectations as the bot unit tests
  // (tests/test_custom_commands_g14.py TestTemplateVariables), with
  // the dashboard sample values in place of live member/guild data.
  assert.deepEqual(Object.keys(SAMPLE_TEMPLATE_VALUES).sort(), [...TEMPLATE_VARIABLES].sort());
  const out = substituteTemplateVariables(
    '{user} {username} @ {server} / {channel}: {args} {bilinmeyen}',
  );
  assert.equal(
    out,
    `${SAMPLE_TEMPLATE_VALUES.user} ${SAMPLE_TEMPLATE_VALUES.username} @ ${SAMPLE_TEMPLATE_VALUES.server} / ${SAMPLE_TEMPLATE_VALUES.channel}: ${SAMPLE_TEMPLATE_VALUES.args} {bilinmeyen}`,
  );
  // Unknown placeholders stay literal.
  assert.equal(substituteTemplateVariables('{nope} {user.id}'), '{nope} {user.id}');
  // @everyone arriving via a substituted value is still neutralised
  // (substitute BEFORE sanitise, mirroring render_response_text).
  const rendered = renderPreviewText('selam {username} {args}', {
    ...SAMPLE_TEMPLATE_VALUES, username: '@everyone', args: '@here!',
  });
  assert.ok(!rendered.includes('@everyone'));
  assert.ok(rendered.includes('@\u200beveryone'));
  assert.ok(rendered.includes('@\u200bhere'));
  assert.equal(sanitiseForPreview('selam @everyone ve @HERE!').includes('@everyone'), false);
  // Cap applies after substitution.
  const capped = renderPreviewText(`${'x'.repeat(1990)}{args}`, {
    ...SAMPLE_TEMPLATE_VALUES, args: 'y'.repeat(100),
  });
  assert.equal(capped.length, 2000);
  assert.ok(capped.startsWith('x'.repeat(1990)));
});
