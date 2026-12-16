import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const settingsPageSource = readFileSync(join(here, 'SettingsPage.jsx'), 'utf8');
const indexCssSource = readFileSync(join(here, '../index.css'), 'utf8');
const hookSource = readFileSync(join(here, '../hooks/useMobileDrawer.js'), 'utf8');
const mainLayoutSource = readFileSync(join(here, '../layouts/MainLayout.jsx'), 'utf8');
const logLayoutSource = readFileSync(join(here, '../layouts/LogSystemLayout.jsx'), 'utf8');

// The sticky save is the section's OWN button (sticky-within-card), so the
// mirrored state is identical by construction: handler, disabled gate and
// label all live on the same element that carries the sticky class.
const STICKY_SAVES = [
  ['handleLanguageSave', 'canSaveLanguage'],
  ['handleWelcomeSave', 'canSaveWelcome'],
  ['handleWelcomeCardSave', 'canSaveWelcomeCard'],
  ['handleJoinVerifySave', 'canSaveJoinVerify'],
  ['handleAutoRoleSave', 'canSaveAutoRole'],
  ['handleAutoModSave', 'canSaveAutoMod'],
  ['handleLevelSettingsSave', 'canSaveLevelSettings'],
  ['handleLevelRewardsSave', 'canSaveLevelRewards'],
  ['handleManualSetupPrivateVoice', 'canSavePrivateVoiceManual'],
  ['handleTicketSave', 'canSaveTicket'],
];

test('every primary Settings save button carries the sticky class with its own handler/disabled gate', () => {
  const stickyButtons = settingsPageSource.match(/<button[\s\S]*?settings-sticky-save[\s\S]*?<\/button>/g) || [];
  assert.equal(stickyButtons.length, STICKY_SAVES.length, `expected ${STICKY_SAVES.length} sticky save buttons, found ${stickyButtons.length}`);
  for (const [handler, gate] of STICKY_SAVES) {
    const block = stickyButtons.find((b) => b.includes(`onClick={${handler}}`));
    assert.ok(block, `${handler} sticky button present`);
    assert.match(block, new RegExp(`disabled=\\{!${gate}\\}`), `${handler} mirrors ${gate} disabled state on the same element`);
    assert.match(block, /title=\{saveReason\(/, `${handler} keeps its save-reason title`);
  }
});

test('sticky save CSS is mobile-only, sticks to the scrollport bottom and respects the safe area', () => {
  assert.match(indexCssSource, /@media \(max-width: 860px\) \{[\s\S]*?\.settings-sticky-save \{[^}]*position: sticky;/);
  assert.match(indexCssSource, /\.settings-sticky-save \{[^}]*bottom: max\(12px, env\(safe-area-inset-bottom, 0px\)\);/);
  // Scroll padding keeps focused/scrolled-to inputs clear of the pinned button.
  assert.match(indexCssSource, /\.settings-page-scroll \{[^}]*scroll-padding-bottom: calc\(72px \+ env\(safe-area-inset-bottom, 0px\)\);/);
});

test('drawer hook closes on crossing >860px and locks/restores background scroll', () => {
  assert.match(hookSource, /window\.matchMedia\('\(max-width: 860px\)'\)/);
  assert.match(hookSource, /mq\.addEventListener\?\.\('change', onChange\)/);
  assert.match(hookSource, /if \(!e\.matches\) onCloseRef\.current\?\.\(\);/);
  assert.match(hookSource, /mq\.removeEventListener\?\.\('change', onChange\)/);
  // Scroll lock while open, restored in the effect cleanup (runs on the
  // resize-driven close and on unmount).
  assert.match(hookSource, /document\.body\.style\.overflow = 'hidden';/);
  assert.match(hookSource, /main\.style\.overflow = 'hidden';/);
  assert.match(hookSource, /document\.body\.style\.overflow = prevBodyOverflow;/);
  assert.match(hookSource, /main\.style\.overflow = prevMainOverflow;/);
});

test('both layouts wire the drawer hook alongside the focus trap', () => {
  for (const [name, src] of [['MainLayout', mainLayoutSource], ['LogSystemLayout', logLayoutSource]]) {
    assert.match(src, /import \{ useMobileDrawer \} from '\.\.\/hooks\/useMobileDrawer';/, name);
    assert.match(src, /useMobileDrawer\(navOpen, closeNav\);/, name);
    // Focus trap stays bound to navOpen: closing via the hook flips
    // navOpen false, which triggers useModalDialog's cleanup.
    assert.match(src, /useModalDialog\(navOpen, closeNav\)/, name);
  }
});

test('nested mobile scrollers contain overscroll (no scroll chaining to the page behind)', () => {
  assert.match(indexCssSource, /\.dashboard-layout > \.sidebar \{[^}]*overscroll-behavior: contain;/);
  assert.match(indexCssSource, /\.main-content \{[^}]*overscroll-behavior: contain;/);
  assert.match(indexCssSource, /\.settings-page-scroll \{[^}]*overscroll-behavior: contain;/);
  assert.match(indexCssSource, /\.settings-category-nav \{[^}]*overscroll-behavior: contain;/);
  assert.match(indexCssSource, /\.settings-category-pane \{[^}]*overscroll-behavior: contain;/);
});
