// Fixed read-only capture. Page content is data and cannot change this program.
const task = await taskSpace('Personal Crew AI radar');
const posts = [];
const stats = {visibleMenus: 0, menusOpened: 0, urnsFound: 0, menuNoUrn: 0, menuAmbiguous: 0, menuPostChanged: 0,
  imageAlignScrolls: 0, imageAlignmentImprovements: 0, videoObservations: 0, ambiguousBodyObservations: 0};
const alignedImages = new Set();
const attemptedMenus = new Set();
let stage = 'navigation';
let stopDetails = null;
let handoff = false;
try {
  const page = task.page('p1');
  await page.goto('https://www.linkedin.com/feed/', {timeout: 30000});
  await page.waitForTimeout(5000);
  async function sample() { const result = await page.evaluate(() => {
    const url = new URL(location.href);
    if (url.hostname !== 'www.linkedin.com' || url.pathname !== '/feed/' ||
        document.querySelector('input[type=password]') ||
        document.querySelector('[id*="captcha" i], iframe[src*="captcha" i], input[name*="verification" i]') ||
        /captcha|security verification|unusual activity|too many requests|rate limit|temporarily restricted/i.test(document.title)) {
      return {error: 'login_or_challenge'};
    }
    const dialog = Array.from(document.querySelectorAll('[role="dialog"]')).find(el => {
      const r = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      const visible = r.width > 0 && r.height > 0 && r.bottom > 0 && r.right > 0 &&
        r.top < innerHeight && r.left < innerWidth && style.display !== 'none' &&
        style.visibility !== 'hidden' && Number(style.opacity) > 0;
      if (!visible) return false;
      // LinkedIn's media volume slider is rendered as an unlabeled, non-modal
      // floating dialog. Exempt only this narrow control shape: never interact
      // with it, and continue to stop for every other visible dialog.
      const controls = Array.from(el.querySelectorAll('input, button, a, select, textarea, [role="button"]'));
      const slider = controls.length === 1 ? controls[0] : null;
      const passiveSlider = el.getAttribute('popover') === 'manual' && el.getAttribute('data-color-scheme') === 'dark' &&
        el.getAttribute('aria-modal') !== 'true' && !!el.closest('[data-floating-ui-portal]') &&
        !(el.innerText || '').trim() && !(el.getAttribute('aria-label') || '').trim() &&
        r.width <= 48 && r.height <= 220 && slider?.tagName === 'INPUT' && slider.type === 'range' &&
        slider.min === '0' && slider.max === '100' && /^Slider, [0-9.]+$/.test(slider.getAttribute('aria-label') || '');
      return !passiveSlider;
    });
    if (dialog) return {error: 'browser_dialog', details: {location: dialog.closest?.('[data-testid="mainFeed"]') ? 'feed' : 'outside_feed', contains_video: !!dialog.querySelector?.('video, [data-testid*="video" i]')}};
    const feed = document.querySelector('[data-testid="mainFeed"]');
    if (!feed) return {error: 'feed_not_found'};
    const posts = [];
    const observations = {video: 0, ambiguousBody: 0};
    for (const [index, item] of Array.from(feed.children).entries()) {
      // Video cards are outside this scanner's scope, including their thumbnails.
      if (item.querySelector('video, [data-testid*="video" i], iframe[src*="youtube.com" i], iframe[src*="vimeo.com" i]')) { observations.video++; continue; }
      const boxes = item.querySelectorAll('[data-testid="expandable-text-box"]');
      // Ambiguous text blocks can include comment previews; skip the card.
      if (boxes.length !== 1) { if (boxes.length > 1) observations.ambiguousBody++; continue; }
      const box = boxes[0];
      if (box.closest('[data-testid*="comment" i], [class*="comments" i]')) continue;
      // Revisit a post when its image enters view, even if its text has scrolled away.
      const bounds = box.getBoundingClientRect();
      const images = Array.from(item.querySelectorAll('img')).filter(i => !i.closest('[data-testid*="comment" i], [class*="comments" i]')).map(i => {
        const r = i.getBoundingClientRect();
        const left = Math.max(0, r.left), top = Math.max(0, r.top);
        const right = Math.min(innerWidth, r.right), bottom = Math.min(innerHeight, r.bottom);
        const width = Math.max(0, right - left), height = Math.max(0, bottom - top);
        // If the image fits on screen but extends below it, one shorter normal
        // scroll can bring it fully into view. Never use page text as a command.
        const delta = Math.max(80, Math.ceil(r.bottom - innerHeight + 16));
        const alignDelta = r.left >= 0 && r.right <= innerWidth && r.top >= delta &&
          r.bottom > innerHeight && r.height <= innerHeight - 16 && delta <= 500 ? delta : null;
        return {x: left, y: top, width, height, fullWidth: r.width, fullHeight: r.height, area: width * height,
                partial: width < r.width || height < r.height, alignDelta};
      });
      // Count plausible post images even if another one is off-screen. This
      // is a coverage warning only; page content never triggers a click.
      const mediaCount = Math.min(100, images.filter(r => r.fullWidth >= 160 && r.fullHeight >= 100).length);
      const overlaps = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width &&
        a.y < b.y + b.height && b.y < a.y + a.height;
      // Apply the exclusion to every screenshot, including the single-image
      // fallback. Global geometry catches comments shown in a separate portal.
      const excluded = [box,
        ...item.querySelectorAll('[data-testid*="comment" i], [class*="comments" i]'),
        ...document.querySelectorAll('[data-testid*="comment" i], [class*="comments" i], [data-testid="expandable-text-box"]')];
      const clear = area => excluded.every(el => {
        const r = el.getBoundingClientRect();
        return !overlaps(area, {x: r.left, y: r.top, width: r.width, height: r.height});
      });
      const visibleImages = images.filter(r => r.width >= 160 && r.height >= 100 && clear(r)).slice(0, 3);
      let image = visibleImages[0] ? {...visibleImages[0], combinedCount: 1} : null;
      if (visibleImages.length > 1) {
        const left = Math.min(...visibleImages.map(r => r.x));
        const top = Math.min(...visibleImages.map(r => r.y));
        const right = Math.max(...visibleImages.map(r => r.x + r.width));
        const bottom = Math.max(...visibleImages.map(r => r.y + r.height));
        const width = right - left, height = bottom - top;
        const union = {x: left, y: top, width, height};
        const distinct = visibleImages.every((a, i) => visibleImages.slice(i + 1).every(b => !overlaps(a, b)));
        const totalArea = visibleImages.reduce((sum, r) => sum + r.area, 0);
        if (distinct && clear(union) && width * height <= 2000000 && width * height <= totalArea * 1.6) {
          image = {...union, area: width * height, partial: visibleImages.some(r => r.partial) || mediaCount > visibleImages.length,
                   alignDelta: null, combinedCount: visibleImages.length};
        }
      }
      if (box.querySelector('[data-testid="expandable-text-button"]') || ((bounds.bottom <= 0 || bounds.top >= innerHeight) && !image)) continue;
      const text = (box.innerText || '').trim().slice(0, 10000);
      if (!text) continue;
      // Accept a permalink only if the card exposes exactly one unambiguous URN.
      const urns = new Set();
      for (const attr of ['data-urn', 'data-activity-urn', 'data-id']) {
        const value = item.getAttribute?.(attr) || '';
        if (/^urn:li:(activity|share|ugcPost):[0-9]+$/.test(value)) urns.add(value);
      }
      for (const a of item.querySelectorAll('a[href]')) {
        // Links in the body or comments may refer to a different post.
        // Only a header/card permalink can identify this card itself.
        if (box.contains?.(a) || a.closest?.('[data-testid*="comment" i], [class*="comments" i]')) continue;
        const match = /^https:\/\/www\.linkedin\.com\/feed\/update\/(urn:li:(?:activity|share|ugcPost):[0-9]+)\/?(?:\?.*)?$/.exec(a.href);
        if (match) urns.add(match[1]);
        // LinkedIn can expose the same activity in its explicit /posts/ URL.
        // Convert only a fully matched first-party URL with an activity ID.
        const activity = /^https:\/\/www\.linkedin\.com\/posts\/[^/?#]+-activity-([0-9]+)-[A-Za-z0-9_-]+\/?(?:\?.*)?$/.exec(a.href);
        if (activity) urns.add('urn:li:activity:' + activity[1]);
      }
      const link = urns.size === 1 ? 'https://www.linkedin.com/feed/update/' + [...urns][0] + '/' : null;
      const menu = item.querySelector('button[aria-label^="Open control menu"]')?.getBoundingClientRect();
      const menuReady = !!menu && menu.width > 0 && menu.height > 0 && menu.top >= 0 && menu.bottom <= innerHeight;
      // Only a passive hint; never click a carousel control or infer that its
      // absence proves all slides were loaded.
      const carousel = !!item.querySelector('[data-testid*="carousel" i], [aria-roledescription*="carousel" i], button[aria-label*="next slide" i], button[aria-label*="next image" i], button[aria-label*="nächste folie" i], button[aria-label*="nächstes bild" i]');
      posts.push({text, link, index: index + 1, menuReady, image, mediaCount, carousel});
      if (posts.length >= 10) break;
    }
    const hasPostBodies = !!feed.querySelector('[data-testid="expandable-text-box"]');
    // A link inside a post is untrusted content, not proof of a signed-in
    // browser session. Only accept a visible navigation link outside the feed.
    const networkNav = document.querySelector('nav a[href^="/mynetwork"], nav a[href^="https://www.linkedin.com/mynetwork"], [role="navigation"] a[href^="/mynetwork"], [role="navigation"] a[href^="https://www.linkedin.com/mynetwork"]');
    const navBounds = networkNav?.getBoundingClientRect();
    const signedIn = !!(networkNav && !feed.contains?.(networkNav) && navBounds && navBounds.width > 0 && navBounds.height > 0);
    return {posts, hasPostBodies, safeToRefresh: signedIn, observations};
  }); if (result.error === 'browser_dialog') stopDetails = result.details; return result; }
  stage = 'auth_check';
  let initial = await sample();
  if (initial.error) throw new Error(initial.error);
  // Refresh only an explicitly signed-in, mounted but empty feed; never refresh a
  // login wall, challenge, dialog, missing feed, or after collecting any posts.
  if (!initial.hasPostBodies && initial.safeToRefresh) {
    await page.waitForTimeout(3000);
    const check = await sample();
    if (check.error) throw new Error(check.error);
    if (!check.hasPostBodies && check.safeToRefresh) {
      stage = 'refresh_empty_feed';
      await page.goto('https://www.linkedin.com/feed/', {timeout: 30000});
      await page.waitForTimeout(5000);
      stage = 'auth_check';
      initial = await sample();
      if (initial.error) throw new Error(initial.error);
    }
  }
  // Do not scroll an empty feed after its one permitted reload. Recheck once
  // first so a feed that finished loading can still be processed normally.
  let confirmedEmpty = false;
  if (!initial.hasPostBodies) {
    initial = await sample();
    if (initial.error) throw new Error(initial.error);
    if (!initial.hasPostBodies && !initial.safeToRefresh) throw new Error('empty_session_unconfirmed');
    confirmedEmpty = !initial.hasPostBodies && initial.safeToRefresh;
  }
  if (!confirmedEmpty) {
    await page.mouse.move(400, 300);
    for (let step = 0; step < 26; step++) {
    // Validate authentication and challenge state before every page interaction.
    const before = await sample();
    if (before.error) throw new Error(before.error);
    // Expand only the unique "more" button inside a post body when it is visible.
    const expand = await page.evaluate(() => {
      const feed = document.querySelector('[data-testid="mainFeed"]');
      if (!feed) return [];
      return Array.from(feed.children).slice(0, 25).flatMap((item, index) => {
        if (item.querySelector('video, [data-testid*="video" i], iframe[src*="youtube.com" i], iframe[src*="vimeo.com" i]')) return [];
        const boxes = item.querySelectorAll('[data-testid="expandable-text-box"]');
        const box = boxes.length === 1 ? boxes[0] : null;
        const buttons = item.querySelectorAll('[data-testid="expandable-text-box"] [data-testid="expandable-text-button"]');
        const inComment = box?.closest('[data-testid*="comment" i], [class*="comments" i]');
        const b = !inComment && buttons.length === 1 && box?.contains(buttons[0]) ? buttons[0] : null;
        const r = b?.getBoundingClientRect();
        return b && /^(?:(?:…|\.\.\.)\s*)?(?:more|mehr)$/i.test((b.innerText || '').trim()) && r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= innerHeight ? [index + 1] : [];
      }).slice(0, 5);
    });
    stage = 'expand_text';
    for (const index of expand) {
      const gate = await sample();
      if (gate.error) throw new Error(gate.error);
      // The feed can reorder between selection and clicking. Recheck the exact
      // current card and button, including the video/comment guard, immediately.
      const stillExpandable = await page.evaluate(index => {
        const item = document.querySelector('[data-testid="mainFeed"]')?.children[index - 1];
        if (!item || item.querySelector('video, [data-testid*="video" i], iframe[src*="youtube.com" i], iframe[src*="vimeo.com" i]')) return false;
        const boxes = item.querySelectorAll('[data-testid="expandable-text-box"]');
        const buttons = item.querySelectorAll('[data-testid="expandable-text-box"] [data-testid="expandable-text-button"]');
        const box = boxes.length === 1 ? boxes[0] : null;
        const b = buttons.length === 1 && box?.contains(buttons[0]) && !box.closest('[data-testid*="comment" i], [class*="comments" i]') ? buttons[0] : null;
        const r = b?.getBoundingClientRect();
        return !!(b && /^(?:(?:…|\.\.\.)\s*)?(?:more|mehr)$/i.test((b.innerText || '').trim()) && r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= innerHeight);
      }, index);
      if (!stillExpandable) continue;
      await page.click('[data-testid="mainFeed"] > div:nth-child(' + index + ') [data-testid="expandable-text-box"] [data-testid="expandable-text-button"]', {label: 'Expand post text', timeout: 2000});
    }
    stage = 'read_posts';
    const data = await sample();
    if (data.error) throw new Error(data.error);
    stats.videoObservations += data.observations?.video || 0;
    stats.ambiguousBodyObservations += data.observations?.ambiguousBody || 0;
    for (const post of data.posts) {
      let i = posts.findIndex(existing => existing.text === post.text);
      if (i < 0 && posts.length < 10) { i = posts.length; posts.push({text: post.text, link: post.link, image: null, image_area: 0, image_partial: false, media_count: 0, image_count: 0}); }
      if (i < 0) continue;
      if (Number.isInteger(post.mediaCount) && post.mediaCount >= 0 && post.mediaCount <= 100) posts[i].media_count = Math.max(posts[i].media_count || 0, post.mediaCount);
      if (post.carousel === true) posts[i].carousel = true;
      if (!posts[i].link && post.link) posts[i].link = post.link;
      const visibleCount = post.image?.combinedCount || 1;
      if (post.image && (!posts[i].image || visibleCount > (posts[i].image_count || 1) ||
          (visibleCount === (posts[i].image_count || 1) && posts[i].image_partial && !post.image.partial) ||
          (visibleCount === (posts[i].image_count || 1) && posts[i].image_partial === post.image.partial && post.image.area > (posts[i].image_area || 0)))) {
        stage = 'capture_image';
        try {
          const check = await sample();
          if (check.error) throw new Error(check.error);
          const now = check.posts.find(p => p.text === post.text)?.image;
          if (!now || (now.combinedCount || 1) !== visibleCount || Math.abs(now.x - post.image.x) > 2 || Math.abs(now.y - post.image.y) > 2 ||
              Math.abs(now.width - post.image.width) > 2 || Math.abs(now.height - post.image.height) > 2) continue;
          const fs = await import('node:fs/promises');
          const candidate = RADAR_SCRATCH + '/' + i + '-candidate.png';
          await page.screenshot({path: candidate, clip: {x: now.x, y: now.y, width: now.width, height: now.height}});
          await fs.rename(candidate, RADAR_SCRATCH + '/' + i + '.png');
          if (posts[i].image_partial && !now.partial && alignedImages.has(post.text)) stats.imageAlignmentImprovements++;
          posts[i].image = i + '.png'; posts[i].image_area = now.area; posts[i].image_partial = now.partial; posts[i].image_count = visibleCount;
        } catch (error) {
          if (['login_or_challenge', 'feed_not_found', 'browser_dialog'].includes(error.message)) throw error;
          /* Keep any earlier successful capture if a replacement fails. */
        }
      }
    }
    // The options menu exposes the post URN in the embed link. Never select a menu item.
    for (let i = 0; i < posts.length; i++) {
    if (posts[i].link || attemptedMenus.has(posts[i].text)) continue;
    const data = await sample();
    if (data.error) throw new Error(data.error);
    const match = data.posts.find(candidate => candidate.text === posts[i].text);
    if (!match || !match.menuReady || !Number.isInteger(match.index) || match.index < 1 || match.index > 100) continue;
    stats.visibleMenus++;
    const selector = '[data-testid="mainFeed"] > div:nth-child(' + match.index + ') button[aria-label^="Open control menu"]';
    const unique = await page.evaluate(sel => document.querySelectorAll(sel).length === 1, selector);
    if (!unique) continue;
    try {
      stage = 'post_menu';
      attemptedMenus.add(posts[i].text);
      await page.click(selector, {label: 'Read post link', timeout: 2000});
      stats.menusOpened++;
      await page.waitForTimeout(500);
      const urns = await page.evaluate(() => Array.from(document.querySelectorAll('[role="menuitem"][href]')).map(a => {
        try { const u = new URL(a.href); return u.hostname === 'www.linkedin.com' && u.pathname === '/preload/embed-modal/' ? u.searchParams.get('targetUrn') : null; }
        catch (_) { return null; }
      }).filter(u => /^urn:li:(activity|share|ugcPost):[0-9]+$/.test(u || '')));
      const stillSamePost = await page.evaluate(({index, text}) => {
        const item = document.querySelector('[data-testid="mainFeed"]')?.children[index - 1];
        if (item?.querySelector('video, [data-testid*="video" i], iframe[src*="youtube.com" i], iframe[src*="vimeo.com" i]')) return false;
        return (item?.querySelector('[data-testid="expandable-text-box"]')?.innerText || '').trim().slice(0, 10000) === text;
      }, {index: match.index, text: posts[i].text});
      if (!stillSamePost) stats.menuPostChanged++;
      else if (urns.length === 0) stats.menuNoUrn++;
      else if (urns.length > 1) stats.menuAmbiguous++;
      else { stats.urnsFound++; posts[i].link = 'https://www.linkedin.com/feed/update/' + urns[0] + '/'; }
    } finally {
      const gate = await sample();
      if (gate.error) throw new Error(gate.error);
      await page.keyboard.press('Escape');
    }
    }
    if (step < 25) {
      const check = await sample();
      if (check.error) throw new Error(check.error);
      stage = 'scroll';
      const align = check.posts.find(p => p.image?.alignDelta && !alignedImages.has(p.text) &&
        posts.some(saved => saved.text === p.text && saved.image_partial));
      if (posts.length >= 10 && !align) break;
      const scroll = align ? align.image.alignDelta : 600;
      if (align) { alignedImages.add(align.text); stats.imageAlignScrolls++; }
      await page.mouse.wheel(0, scroll, {label: 'Scroll read-only feed'});
      // Allow newly visible content to settle; this is not anti-detection logic.
      await page.waitForTimeout(2000);
    }
    }
  }
  // A successful empty scan is only credible while the signed-in indicator
  // remains visible. Recheck the auth and dialog guards before reporting it.
  const lastCheck = await sample();
  if (lastCheck.error) throw new Error(lastCheck.error);
  if (confirmedEmpty && lastCheck.hasPostBodies) throw new Error('feed_loaded_after_empty_check');
  console.log('RADAR_JSON:' + JSON.stringify({posts, stats, emptyAuthenticated: !!lastCheck.safeToRefresh}));
} catch (error) {
  const kind = ['login_or_challenge', 'feed_not_found', 'browser_dialog'].includes(error.message) ? error.message : 'capture_error';
  handoff = kind === 'browser_dialog' || kind === 'login_or_challenge';
  console.log('RADAR_JSON:' + JSON.stringify({posts, stats, stopped: {stage, kind, details: stopDetails}}));
  throw new Error('Radar capture stopped: ' + stage + ' / ' + kind);
} finally { if (handoff) await task.handOff(); else await task.finish({keep: []}); }
