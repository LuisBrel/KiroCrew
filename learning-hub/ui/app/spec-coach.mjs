/** Interactive Spec Writing Coach for Stages 1–2 (Align & Spec & Arch).
 *  Helps learners unfamiliar with writing software specifications turn a goal into
 *  inputs, outputs, invariants, edge cases, non-goals, and concrete first tests. */
import {h, button} from './dom.mjs';

const WORKED_EXAMPLES = Object.freeze({
  'sql-suite': {
    title: 'Worked Example (SQL): Customer Order Totals Schema & Query Spec',
    spec: `# Spec: Customer Spend Summary
## 1. Problem & Users
- Operations needs total lifetime spend per customer, including customers with zero orders.
## 2. Inputs, Outputs & Data Model
- Schema: customers(id PK, name NOT NULL, tier) 1 -> N orders(id PK, customer_id FK, amount_cents >= 0).
- Output query columns: (name, order_count, COALESCE(SUM(amount_cents), 0) AS total_cents).
## 3. Invariants & Edge Cases
- No orphan orders (FOREIGN KEY on customer_id); amount_cents cannot be negative (CHECK >= 0).
- Edge case: Customer 'Sam' with 0 orders must still appear with order_count=0, total_cents=0.
## 4. Non-Goals & Acceptance Check
- Currency conversion is out of scope; tests/test_queries.sql verifies 3 customer rows.`,
  },
  'python-tests': {
    title: 'Worked Example (Python): Batch Mean Scorer Spec',
    spec: `# Spec: Clean Batch Mean Scorer
## 1. Problem & Users
- Data pipeline step summarizes validated evaluation scores from JSON records without mutating input.
## 2. Inputs, Outputs & Data Model
- Input: list[dict] where each dict has {"id": str, "score": float} with 0.0 <= score <= 1.0.
- Output: dict {"count": int, "mean": float}.
## 3. Invariants & Edge Cases
- Empty list [] or None -> raise ValueError (never silently divide by zero or return 0.0).
- Score < 0 or > 1 -> raise ValueError. Caller's input list must remain unchanged.
## 4. Non-Goals & Acceptance Check
- Disk persistence & plotting out of scope. First test: score_batch([]) raises ValueError.`,
  },
});

export function annotatedSpecTemplate(project) {
  const isSql = project?.runner === 'sql-suite';
  const title = project?.title || 'My Project';
  if (isSql) {
    return `# Project Spec: ${title}\n\n`
      + `## 1. Problem & Users\n`
      + `- Who reads this database/query? What question must it answer accurately?\n\n`
      + `## 2. Tables, Columns & Relationships\n`
      + `- Entities and cardinality (e.g. customers 1 -> N orders):\n`
      + `- Output columns and exact sorting:\n\n`
      + `## 3. Constraints, NULLs & Edge Cases\n`
      + `- Which columns are NOT NULL, UNIQUE, or CHECK(...) >= 0?\n`
      + `- What should happen for missing/zero-match rows (LEFT JOIN + COALESCE)?\n\n`
      + `## 4. Non-Goals & Verification Query\n`
      + `- Out of scope:\n`
      + `- First test query in tests/test_queries.sql:\n`;
  }
  return `# Project Spec: ${title}\n\n`
    + `## 1. Problem & Users\n`
    + `- What problem does this solve, and what single concrete task should work end-to-end?\n\n`
    + `## 2. Inputs, Outputs & Data Model\n`
    + `- Input arguments (types & units, e.g. list[dict], Non-empty str):\n`
    + `- Exact return shape/value (not print!):\n\n`
    + `## 3. Invariants & Edge Cases\n`
    + `- Rule that must NEVER break (e.g. output length matches valid rows; input not mutated):\n`
    + `- Edge cases to reject explicitly (empty [], None, negative, division by zero):\n\n`
    + `## 4. Non-Goals & First Test Case\n`
    + `- Out of scope for v1:\n`
    + `- First unittest assertion in tests/:\n`;
}

export function createSpecCoach({onTeachWithTutor, onInsertTemplate} = {}) {
  let open = true;
  let userToggled = false;
  let currentProject = null;

  const toggleBtn = button('Hide spec guide', {
    cls: 'lh-btn-sm',
    attrs: {'aria-expanded': 'true'},
    onClick: () => {
      userToggled = true;
      open = !open;
      drawState();
    },
  });

  const workedTitle = h('summary', {text: WORKED_EXAMPLES['python-tests'].title});
  const workedCode = h('pre', {class: 'lh-spec-worked-pre'});
  const workedFold = h('details', {class: 'lh-spec-worked'}, workedTitle, workedCode);

  const teachBtn = button('Teach me specs step-by-step', {
    icon: 'chat',
    primary: true,
    cls: 'lh-btn-sm',
    onClick: () => onTeachWithTutor?.(currentProject),
  });
  const insertBtn = button('Fill guided spec template', {
    icon: 'note',
    cls: 'lh-btn-sm',
    onClick: () => onInsertTemplate?.(currentProject),
  });

  const bodyEl = h('div', {class: 'lh-spec-coach-body'},
    h('div', {class: 'lh-spec-steps-grid'},
      h('div', {class: 'lh-spec-step-card'},
        h('strong', {text: '1. Problem & Users'}),
        h('p', {class: 'lh-small', text: 'Write 1–2 sentences naming who runs it and what answer or output they expect.'})),
      h('div', {class: 'lh-spec-step-card'},
        h('strong', {text: '2. Inputs & Exact Output'}),
        h('p', {class: 'lh-small', text: 'Name the input shape (e.g. list[dict], CSV rows) and the exact return type—not vague guesses.'})),
      h('div', {class: 'lh-spec-step-card'},
        h('strong', {text: '3. Rules & Edge Cases'}),
        h('p', {class: 'lh-small', text: 'State invariants that never break plus empty, None, duplicate, or zero-division inputs.'})),
      h('div', {class: 'lh-spec-step-card'},
        h('strong', {text: '4. Non-Goals -> First Test'}),
        h('p', {class: 'lh-small', text: 'List what you are skipping cleanly, then turn 1 rule + 1 edge case directly into a unittest.'}))),
    workedFold,
    h('div', {class: 'lh-row', style: {gap: '8px', flexWrap: 'wrap'}}, teachBtn, insertBtn));

  const root = h('section', {
    class: 'lh-spec-coach',
    dataset: {part: 'spec-coach'},
    attrs: {'aria-label': 'Specification writing guide'},
  },
  h('div', {class: 'lh-spec-coach-head'},
    h('div', null,
      h('span', {class: 'lh-kicker', text: 'Spec Guide · Learn Before Coding'}),
      h('strong', {class: 'lh-spec-coach-title', text: 'Never written a software spec before? Follow these 4 steps:'})),
    toggleBtn),
  bodyEl);

  function drawState() {
    bodyEl.hidden = !open;
    const span = toggleBtn.querySelector('span');
    if (span) span.textContent = open ? 'Hide spec guide' : 'Show spec guide';
    toggleBtn.setAttribute('aria-expanded', String(open));
  }

  function update(project, activePath) {
    currentProject = project || null;
    const isSpecStage = project?.stage === 'align' || project?.stage === 'spec';
    const isSpecFile = String(activePath || '') === 'spec.md';
    if (!userToggled) open = isSpecStage && isSpecFile;
    const ex = project?.runner === 'sql-suite' ? WORKED_EXAMPLES['sql-suite'] : WORKED_EXAMPLES['python-tests'];
    workedTitle.textContent = ex.title;
    workedCode.textContent = ex.spec;
    drawState();
  }

  return {
    el: root,
    update,
    setOpen(next) {
      userToggled = true;
      open = Boolean(next);
      drawState();
    },
    isOpen: () => open,
  };
}
