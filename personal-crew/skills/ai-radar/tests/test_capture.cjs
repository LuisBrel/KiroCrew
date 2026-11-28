const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const source = fs.readFileSync(path.join(__dirname, '../scripts/capture.js'), 'utf8');

async function run(challengeAt, realSample = false, blankFeed = false, dialog = false, realExpand = false, onClick = null, beforeRecheck = null, scratch = '/tmp/not-used', menuUrns = null, onWheel = null, mockPosts = null, alwaysEmpty = false) {
  const actions = [];
  const clips = [];
  let checks = 0;
  let output = '';
  const page = {
    goto: async () => actions.push('goto'),
    waitForTimeout: async () => {},
    evaluate: async (fn, arg) => {
      if (fn.toString().includes('const url = new URL(location.href)')) {
        checks++;
        if (checks === challengeAt) return {error: 'login_or_challenge'};
        if (realSample) return fn();
        return {posts: alwaysEmpty ? [] : mockPosts || [{text: 'fixture post', link: menuUrns ? null : 'https://www.linkedin.com/feed/update/urn:li:activity:1/', image: null, index: 1, menuReady: !!menuUrns}],
                hasPostBodies: alwaysEmpty ? false : !blankFeed || checks > 2, safeToRefresh: !dialog};
      }
      if (menuUrns && fn.toString().includes('querySelectorAll(sel).length === 1')) return true;
      if (menuUrns && fn.toString().includes("searchParams.get('targetUrn')")) return menuUrns;
      if (menuUrns && fn.toString().includes("slice(0, 10000) === text")) return true;
      if (realExpand && fn.toString().includes('Array.from(feed.children).slice(0, 25)')) return fn();
      if (realExpand && fn.toString().includes('children[index - 1]')) { if (beforeRecheck) beforeRecheck(); return fn(arg); }
      return [];
    },
    mouse: {move: async () => actions.push('move'), wheel: async (_x, y) => {actions.push('wheel'); if (onWheel) onWheel(y);}},
    click: async selector => { actions.push('click'); if (onClick) onClick(selector); },
    screenshot: async opts => { actions.push('screenshot'); clips.push(opts.clip); fs.writeFileSync(opts.path, 'fixture'); },
    keyboard: {press: async () => actions.push('key')},
  };
  const task = {page: () => page, finish: async () => actions.push('finish'), handOff: async () => actions.push('handoff')};
  const execute = new AsyncFunction('taskSpace', 'RADAR_SCRATCH', 'console', source);
  let error = '';
  try { await execute(async () => task, scratch, {log: line => { output = line; }}); }
  catch (e) { error = e.message; }
  return {actions, output, error, checks, clips};
}

(async () => {
  const initial = await run(1);
  assert.match(initial.error, /login_or_challenge/);
  assert.deepEqual(initial.actions, ['goto', 'handoff']);
  const changed = await run(2);
  assert.match(changed.error, /login_or_challenge/);
  assert.deepEqual(changed.actions, ['goto', 'move', 'handoff']);
  const normal = await run(0);
  assert.equal(normal.error, '');
  assert.equal(normal.actions.filter(x => x === 'wheel').length, 25);
  assert.equal(normal.actions.includes('click'), false);
  assert.equal(JSON.parse(normal.output.slice('RADAR_JSON:'.length)).posts.length, 1);
  const fullSample = Array.from({length: 10}, (_, i) => ({text: 'post ' + i, link: 'https://www.linkedin.com/feed/update/urn:li:activity:' + (i + 1) + '/', image: null}));
  const fullRun = await run(0, false, false, false, false, null, null, '/tmp/not-used', null, null, fullSample);
  assert.equal(JSON.parse(fullRun.output.slice('RADAR_JSON:'.length)).posts.length, 10);
  assert.equal(fullRun.actions.filter(x => x === 'wheel').length, 0);
  const lateChallenge = await run(fullRun.checks, false, false, false, false, null, null, '/tmp/not-used', null, null, fullSample);
  assert.match(lateChallenge.error, /login_or_challenge/);
  assert.equal(lateChallenge.actions.includes('handoff'), true);
  assert.equal(lateChallenge.actions.includes('finish'), false);
  // A missing link is recovered only from one unambiguous menu URN. Multiple
  // menu targets never become a guessed post link.
  const recovered = await run(0, false, false, false, false, null, null, '/tmp/not-used', ['urn:li:activity:42']);
  const recoveredPost = JSON.parse(recovered.output.slice('RADAR_JSON:'.length)).posts[0];
  assert.equal(recoveredPost.link, 'https://www.linkedin.com/feed/update/urn:li:activity:42/');
  assert.equal(recovered.actions.filter(x => x === 'click').length, 1);
  assert.equal(recovered.actions.filter(x => x === 'key').length, 1);
  const ambiguous = await run(0, false, false, false, false, null, null, '/tmp/not-used', ['urn:li:activity:42', 'urn:li:activity:43']);
  const ambiguousPost = JSON.parse(ambiguous.output.slice('RADAR_JSON:'.length)).posts[0];
  assert.equal(ambiguousPost.link, null);
  assert.equal(ambiguous.actions.filter(x => x === 'click').length, 1);
  const blank = await run(0, false, true);
  assert.equal(blank.error, '');
  assert.equal(blank.actions.filter(x => x === 'goto').length, 2);
  const trulyEmpty = await run(0, false, false, false, false, null, null, '/tmp/not-used', null, null, null, true);
  assert.equal(trulyEmpty.error, '');
  assert.equal(trulyEmpty.actions.filter(x => x === 'goto').length, 2);
  assert.equal(trulyEmpty.actions.includes('wheel'), false);
  assert.equal(trulyEmpty.actions.includes('move'), false);
  assert.equal(JSON.parse(trulyEmpty.output.slice('RADAR_JSON:'.length)).emptyAuthenticated, true);
  const unconfirmedEmpty = await run(0, false, false, true, false, null, null, '/tmp/not-used', null, null, null, true);
  assert.match(unconfirmedEmpty.error, /capture_error/);
  assert.equal(unconfirmedEmpty.actions.includes('wheel'), false);
  const blankChallenge = await run(2, false, true);
  assert.match(blankChallenge.error, /login_or_challenge/);
  assert.equal(blankChallenge.actions.filter(x => x === 'goto').length, 1);
  assert.equal(blankChallenge.actions.includes('wheel'), false);
  const blankDialog = await run(0, false, true, true);
  assert.equal(blankDialog.actions.filter(x => x === 'goto').length, 1);
  const box = text => ({innerText: text, closest: () => null, querySelector: () => null,
                        getBoundingClientRect: () => ({left: 900, right: 1000, top: 10, bottom: 20, width: 100, height: 10})});
  const card = (boxes, video = false) => ({querySelectorAll: selector => selector.includes('] [') ? [] : selector.includes('expandable-text-box') ? boxes : [],
    querySelector: selector => video && selector.startsWith('video,') ? {} : null});
  const videoBox = box('video post');
  videoBox.contains = () => true;
  const videoButton = {innerText: '… more', getBoundingClientRect: () => ({top: 10, bottom: 20, width: 10, height: 10})};
  const videoCard = {querySelector: selector => selector.startsWith('video,') ? {} : null,
    querySelectorAll: selector => selector.includes('] [') ? [videoButton] : selector.includes('expandable-text-box') ? [videoBox] : []};
  const feed = {children: [card([box('post body')]), card([box('post'), box('comment preview')]), videoCard], querySelector: () => ({})};
  global.location = {href: 'https://www.linkedin.com/feed/'};
  global.innerHeight = 800;
  global.innerWidth = 1200;
  global.getComputedStyle = el => el.style || {display: 'block', visibility: 'visible', opacity: '1'};
  global.document = {title: 'Feed | LinkedIn', querySelector: selector => selector.includes('mainFeed') ? feed : null, querySelectorAll: () => []};
  const dom = await run(0, true, false, false, true);
  assert.equal(dom.error, '');
  const captured = JSON.parse(dom.output.slice('RADAR_JSON:'.length)).posts;
  assert.deepEqual(captured.map(item => item.text), ['post body']);
  assert.equal(dom.actions.includes('click'), false);
  const navAnchor = {getBoundingClientRect: () => ({width: 30, height: 20})};
  const normalSelector = global.document.querySelector;
  global.document.querySelector = selector => selector.includes('mynetwork') ? navAnchor : normalSelector(selector);
  feed.contains = node => node === navAnchor;
  const spoofedNav = await run(0, true, false, false, false);
  assert.equal(JSON.parse(spoofedNav.output.slice('RADAR_JSON:'.length)).emptyAuthenticated, false);
  feed.contains = () => false;
  const genuineNav = await run(0, true, false, false, false);
  assert.equal(JSON.parse(genuineNav.output.slice('RADAR_JSON:'.length)).emptyAuthenticated, true);
  global.document.querySelector = normalSelector;
  // A tall, partially visible post image is clipped to its own visible bounds.
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'radar-capture-test-'));
  const pic = {closest: () => null, getBoundingClientRect: () => ({left: 50, top: -100, right: 450, bottom: 300, width: 400, height: 400})};
  const imgBox = box('image post');
  const imgCard = card([imgBox]);
  const baseQuery = imgCard.querySelectorAll;
  imgCard.getAttribute = name => name === 'data-urn' ? 'urn:li:activity:123' : null;
  imgCard.querySelectorAll = selector => selector === 'img' ? [pic] : baseQuery(selector);
  feed.children = [imgCard];
  try {
    const imageRun = await run(0, true, false, false, false, null, null, scratch);
    const imagePosts = JSON.parse(imageRun.output.slice('RADAR_JSON:'.length)).posts;
    assert.equal(imagePosts[0].link, 'https://www.linkedin.com/feed/update/urn:li:activity:123/');
    assert.equal(imagePosts[0].image_partial, true);
    assert.equal(imagePosts[0].image, '0.png');
    assert.equal(imageRun.actions.filter(x => x === 'screenshot').length, 1);
    const anotherPic = {closest: () => null, getBoundingClientRect: () => ({left: 500, top: 100, right: 800, bottom: 300, width: 300, height: 200})};
    const offscreenPic = {closest: () => null, getBoundingClientRect: () => ({left: 500, top: 900, right: 800, bottom: 1100, width: 300, height: 200})};
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic, anotherPic, offscreenPic] : baseQuery(selector);
    const multiRun = await run(0, true, false, false, false, null, null, scratch);
    const multiPost = JSON.parse(multiRun.output.slice('RADAR_JSON:'.length)).posts[0];
    assert.equal(multiPost.media_count, 3);
    assert.equal(multiPost.image_count, 2);
    assert.equal(multiPost.image_partial, true); // the third image was off screen
    assert.equal(multiRun.actions.filter(x => x === 'screenshot').length, 1);
    assert.deepEqual(multiRun.clips[0], {x: 50, y: 0, width: 750, height: 300});
    const thirdPic = {closest: () => null, getBoundingClientRect: () => ({left: 800, top: 100, right: 1100, bottom: 300, width: 300, height: 200})};
    const initialBoxBounds = imgBox.getBoundingClientRect;
    imgBox.getBoundingClientRect = () => ({left: 0, right: 100, top: 700, bottom: 720, width: 100, height: 20});
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic, anotherPic, thirdPic] : baseQuery(selector);
    const threeRun = await run(0, true, false, false, false, null, null, scratch);
    const threePost = JSON.parse(threeRun.output.slice('RADAR_JSON:'.length)).posts[0];
    assert.equal(threePost.image_count, 3);
    assert.equal(threePost.media_count, 3);
    assert.equal(threePost.image_partial, true);
    assert.deepEqual(threeRun.clips, [{x: 50, y: 0, width: 1050, height: 300}]);
    imgBox.getBoundingClientRect = initialBoxBounds;
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic, anotherPic, offscreenPic] : baseQuery(selector);
    const oldCardQuery = imgCard.querySelector;
    imgCard.querySelector = selector => selector.includes('aria-roledescription') ? {} : oldCardQuery(selector);
    const carouselRun = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(carouselRun.output.slice('RADAR_JSON:'.length)).posts[0].carousel, true);
    assert.equal(carouselRun.actions.includes('click'), false);
    imgCard.querySelector = oldCardQuery;
    const previousBox = imgBox.getBoundingClientRect;
    imgBox.getBoundingClientRect = () => ({left: 100, right: 200, top: 100, bottom: 150, width: 100, height: 50});
    const blockedMulti = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(blockedMulti.output.slice('RADAR_JSON:'.length)).posts[0].image_count, 1);
    assert.deepEqual(blockedMulti.clips[0], {x: 500, y: 100, width: 300, height: 200});
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic] : baseQuery(selector);
    const blockedSingleBody = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(blockedSingleBody.output.slice('RADAR_JSON:'.length)).posts[0].image, null);
    assert.equal(blockedSingleBody.actions.includes('screenshot'), false);
    imgBox.getBoundingClientRect = previousBox;
    const commentArea = {getBoundingClientRect: () => ({left: 450, right: 520, top: 100, bottom: 200, width: 70, height: 100})};
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic, anotherPic, offscreenPic] :
      selector.includes('[data-testid*="comment" i]') ? [commentArea] : baseQuery(selector);
    const commentOverlap = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(commentOverlap.output.slice('RADAR_JSON:'.length)).posts[0].image_count, 1);
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic, anotherPic, offscreenPic] : baseQuery(selector);
    const oldDocumentQuery = global.document.querySelectorAll;
    global.document.querySelectorAll = selector => selector.includes('[data-testid*="comment" i]') ? [commentArea] : [];
    const portalOverlap = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(portalOverlap.output.slice('RADAR_JSON:'.length)).posts[0].image_count, 1);
    const overlappingComment = {getBoundingClientRect: () => ({left: 100, right: 200, top: 100, bottom: 150, width: 100, height: 50})};
    global.document.querySelectorAll = selector => selector.includes('[data-testid*="comment" i]') ? [overlappingComment] : [];
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic] : baseQuery(selector);
    const blockedSingleComment = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(blockedSingleComment.output.slice('RADAR_JSON:'.length)).posts[0].image, null);
    assert.equal(blockedSingleComment.actions.includes('screenshot'), false);
    global.document.querySelectorAll = oldDocumentQuery;
    const overlappingPic = {closest: () => null, getBoundingClientRect: () => ({left: 100, top: 100, right: 400, bottom: 300, width: 300, height: 200})};
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic, overlappingPic] : baseQuery(selector);
    const overlapRun = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(overlapRun.output.slice('RADAR_JSON:'.length)).posts[0].image_count, 1);
    const farPic = {closest: () => null, getBoundingClientRect: () => ({left: 950, top: 500, right: 1150, bottom: 700, width: 200, height: 200})};
    imgCard.querySelectorAll = selector => selector === 'img' ? [pic, farPic] : baseQuery(selector);
    const sparseRun = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(sparseRun.output.slice('RADAR_JSON:'.length)).posts[0].image_count, 1);
    // A fit-sized image extending below the viewport gets one shorter scroll,
    // then the complete image replaces the partial capture.
    let pictureTop = 300;
    const deltas = [];
    const fitPic = {closest: () => null, getBoundingClientRect: () => ({left: 50, top: pictureTop, right: 450, bottom: pictureTop + 600, width: 400, height: 600})};
    imgCard.querySelectorAll = selector => selector === 'img' ? [fitPic] : baseQuery(selector);
    const alignedRun = await run(0, true, false, false, false, null, null, scratch, null,
      y => {deltas.push(y); pictureTop -= y;});
    const alignedPost = JSON.parse(alignedRun.output.slice('RADAR_JSON:'.length)).posts[0];
    const alignedStats = JSON.parse(alignedRun.output.slice('RADAR_JSON:'.length)).stats;
    assert.equal(deltas[0], 116);
    assert.equal(deltas[1], 600);
    assert.equal(alignedPost.image_partial, false);
    assert.equal(alignedStats.imageAlignScrolls, 1);
    assert.equal(alignedStats.imageAlignmentImprovements, 1);
    assert.equal(alignedRun.actions.filter(x => x === 'screenshot').length, 2);
    pictureTop = 300;
    const stalledDeltas = [];
    await run(0, true, false, false, false, null, null, scratch, null, y => stalledDeltas.push(y));
    assert.deepEqual(stalledDeltas, [116, ...Array(24).fill(600)]);
    const tallPic = {closest: () => null, getBoundingClientRect: () => ({left: 50, top: 300, right: 450, bottom: 1500, width: 400, height: 1200})};
    imgCard.querySelectorAll = selector => selector === 'img' ? [tallPic] : baseQuery(selector);
    const tallDeltas = [];
    await run(0, true, false, false, false, null, null, scratch, null, y => tallDeltas.push(y));
    assert.deepEqual(tallDeltas, Array(25).fill(600));
    // Conflicting IDs are not turned into a guessed permalink.
    imgCard.querySelectorAll = selector => selector === 'img' ? [] : selector === 'a[href]' ? [{href: 'https://www.linkedin.com/feed/update/urn:li:activity:456/'}] : baseQuery(selector);
    const conflictRun = await run(0, true, false, false, false, null, null, scratch);
    const conflictPosts = JSON.parse(conflictRun.output.slice('RADAR_JSON:'.length)).posts;
    assert.equal(conflictPosts[0].link, null);

    // An explicit first-party post-header activity URL supplies an exact ID.
    imgCard.getAttribute = () => null;
    const postAnchor = {href: 'https://www.linkedin.com/posts/example_release-activity-789-AbC_1/?tracking=x', closest: () => null};
    imgCard.querySelectorAll = selector => selector === 'img' ? [] : selector === 'a[href]' ? [postAnchor] : baseQuery(selector);
    const activityRun = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(activityRun.output.slice('RADAR_JSON:'.length)).posts[0].link,
      'https://www.linkedin.com/feed/update/urn:li:activity:789/');
    postAnchor.href = 'https://www.linkedin.com.example.org/posts/example-activity-789-AbC/';
    const foreignAnchor = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(foreignAnchor.output.slice('RADAR_JSON:'.length)).posts[0].link, null);
    postAnchor.href = 'https://www.linkedin.com/posts/example_release-activity-789-AbC_1/?tracking=x';
    // Links in the post body or a comment are references, not the card's ID.
    const refBox = box('post body with reference');
    refBox.contains = anchor => anchor === postAnchor;
    const refCard = card([refBox]);
    const refQuery = refCard.querySelectorAll;
    refCard.querySelectorAll = selector => selector === 'a[href]' ? [postAnchor] : refQuery(selector);
    feed.children = [refCard];
    const bodyRef = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(bodyRef.output.slice('RADAR_JSON:'.length)).posts[0].link, null);
    refBox.contains = () => false;
    postAnchor.closest = () => ({});
    const commentRef = await run(0, true, false, false, false, null, null, scratch);
    assert.equal(JSON.parse(commentRef.output.slice('RADAR_JSON:'.length)).posts[0].link, null);

  } finally { fs.rmSync(scratch, {recursive: true, force: true}); }

  // Exercise the real expansion and recheck on post-body controls, not comments.
  const expandable = (label, video = false, comment = false) => {
    const button = {innerText: label, getBoundingClientRect: () => ({top: 10, bottom: 20, width: 10, height: 10})};
    const body = {closest: () => comment ? {} : null, contains: b => b === button};
    return {querySelector: selector => video && selector.startsWith('video,') ? {} : null,
      querySelectorAll: selector => selector.includes('] [') ? [button] : selector.includes('expandable-text-box') ? [body] : []};
  };
  for (const label of ['more', '… more', '... more', 'mehr', '… mehr']) {
    feed.children = [expandable(label)];
    const expanded = await run(0, false, false, false, true, selector => {
      assert.match(selector, /nth-child\(1\)/); feed.children = [];
    });
    assert.equal(expanded.actions.filter(a => a === 'click').length, 1, label);
  }
  for (const bad of [expandable('more', true), expandable('more', false, true), expandable('more comments')]) {
    feed.children = [bad];
    const rejected = await run(0, false, false, false, true);
    assert.equal(rejected.actions.includes('click'), false);
  }
  // If a card becomes a video after it was selected, it must not be clicked.
  feed.children = [expandable('more')];
  const changedToVideo = await run(0, false, false, false, true, null, () => { feed.children = [expandable('more', true)]; });
  assert.equal(changedToVideo.actions.includes('click'), false);
  const hiddenDialog = {style: {display: 'block', visibility: 'hidden', opacity: '1'},
    getBoundingClientRect: () => ({width: 50, height: 50, top: 10, left: 10, right: 60, bottom: 60})};
  global.document.querySelectorAll = () => [hiddenDialog];
  const hidden = await run(0, true);
  assert.equal(hidden.error, '');
  assert.equal(hidden.actions.includes('wheel'), true);
  const slider = {tagName: 'INPUT', type: 'range', min: '0', max: '100', getAttribute: key => key === 'aria-label' ? 'Slider, 0' : null};
  const floatingSlider = {innerText: '', getBoundingClientRect: () => ({width: 32, height: 192, top: 10, left: 10, right: 42, bottom: 202}),
    getAttribute: key => ({popover: 'manual', 'data-color-scheme': 'dark'})[key] || null,
    closest: () => ({}), querySelectorAll: () => [slider]};
  global.document.querySelectorAll = () => [floatingSlider];
  const passive = await run(0, true);
  assert.equal(passive.error, '');
  assert.equal(passive.actions.includes('wheel'), true);
  // A prompt-shaped dialog containing a button is never covered by the exemption.
  global.document.querySelectorAll = () => [{...floatingSlider, querySelectorAll: () => [slider, {tagName: 'BUTTON'}]}];
  const sliderWithButton = await run(0, true);
  assert.match(sliderWithButton.error, /browser_dialog/);
  const genericDialog = {innerText: 'Sign in', getAttribute: () => null, closest: () => null, querySelectorAll: () => [],
    getBoundingClientRect: () => ({width: 50, height: 50, top: 10, left: 10, right: 60, bottom: 60})};
  global.document.querySelectorAll = () => [genericDialog];
  const realDialog = await run(0, true);
  assert.match(realDialog.error, /browser_dialog/);
  assert.deepEqual(realDialog.actions, ['goto', 'handoff']);
  global.document.querySelectorAll = () => [];
  global.location.href = 'https://www.linkedin.com/checkpoint/challenge/';
  const realChallenge = await run(0, true);
  assert.match(realChallenge.error, /login_or_challenge/);
  assert.deepEqual(realChallenge.actions, ['goto', 'handoff']);
  console.log('Capture action-order fixtures passed.');
})().catch(err => { console.error(err); process.exitCode = 1; });
