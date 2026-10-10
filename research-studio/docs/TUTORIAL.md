# Tutorial: your first research project, end to end

This walks one small study from an empty Studio to an exported research bundle. It takes about 30 minutes and needs no model, account or network: everything below also works in the standalone controller. `tests/test_first_run_journey.py` runs the same journey against the real controller on every validation.

The study: *How does increasing sample size change the variability of sample means?* You will answer it with the fixed sampling experiment, which uses synthetic data.

## 0. Open the app

- **In KiroCrew:** install it (START_HERE.md, "Inspect and install into KiroCrew"), then open **Apps → Research Studio**. If the install said it could not reach the running gateway, fully quit KiroCrew, tray icon included, and reopen it first.
- **Standalone:** from the app folder run `python -m backend.server --home <a private folder outside the app>` and open the private URL it prints.

The first time, a banner offers **Take the guided tour**. It is six short steps and never saves anything. **Close** keeps your place; the banner then offers **Resume the tour**. **Skip tour** hides it, and **How it works** in the top bar can start it again at any time. Hover a control, or reach it with Tab, to see what it does.

## 1. Create the project

1. Choose **Create your first project** (or **＋ New project** in the sidebar).
2. Project name: `First reproducibility study`.
3. Research question: `How does increasing sample size change the variability of sample means?`
4. Method pack: **Computational investigation**. Choose **Create project**.

The project opens in **Learn by doing**, the default working mode. You write the attempts; the app records them.

## 2. Make your own first attempt

1. Read checkpoint 1, then **Read the explanation** if you want it. Explanations, hints and worked examples are recorded as assistance.
2. Under **Your attempt**, write your reasoning, for example: *I will compare samples of 25 and 100. If the standard error is σ/√n, the larger samples should vary about half as much.*
3. Choose **Save my attempt**. Typing alone saves nothing; the editor says "Unsaved · kept in this tab" until you save.
4. Choose **Run structural check**. It checks that the attempt has the expected parts, not whether it is right.
5. Under **Review and iterate**, write what you revised or what remains uncertain, tick the acknowledgement and choose **Accept review and advance**. The progression card now shows 1/12.

## 3. Record the evidence you inspected

1. Open **Evidence**. Under **Record an inspected source**, give a title and URL, set **Material you actually inspected** honestly (here: provided material), paste the relevant passage and say what it does not establish. Choose **Save**.
2. A URL is not a verified claim. You will link a claim after the experiment.

## 4. Decide the method before running anything

1. Open **Methods**. Write what you will do and why it answers the question, the **Primary outcome** (the ratio of the two standard deviations) and a **Stopping rule** (one fixed run). Choose **Save protocol revision**.
2. Saving a later protocol revision makes later gates and pending approvals stale, so decide first and run second.

## 5. Plan, approve and run the experiment

1. Open **Experiments**. Keep the sampling inputs (25, 100, 500 repetitions, seed 2026) and choose **Review experiment plan**.
2. Read the approval dialog: the action, its destinations, the scope and expiry, and the exact inputs. Tick the acknowledgement and choose **Approve and start**.
3. The run executes the fixed Python worker locally. Its record appears under **Execution records**, with the observed and predicted ratios (about 0.5) and the code's SHA-256.

## 6. Turn the result into a claim

1. Back in **Evidence**, choose **Link a claim to evidence**. State exactly what the run showed, for example: *In this seeded simulation, means of samples of 100 varied about half as much as means of samples of 25.*
2. Tick the source and the run that bear on it, write the limitations (synthetic data, one seed) and choose your interpretation. Linking a record does not make it support the claim; your interpretation does, and it is recorded as yours.

## 7. Write the manuscript

1. Open **Manuscript**. Choose the **Methods** section, describe what you did and tick the run under the linked records. Choose **Save section revision**.
2. Switch to **Results**, report the observed ratio, link the claim and the run, and save again. **Preview this draft** shows the text as it will read without saving it.
3. Choose **Check provenance links**. Every claim and run your sections cite must exist and be current.

## 8. Export your first research output

Choose **Export research bundle**. The ZIP holds the manuscript, the research records and the reproducibility files. It leaves out learner records and full-text passages; **Export private archive** includes them for your own keeping. Nothing is uploaded or published.

## Where to go next

- Continue the twelve checkpoints in **Learn by doing**, or build a prerequisite in **Foundations & practice**.
- Repeat with a second seed before generalising, and record the decision with **Record a reflection or next action**.
- With the app inside KiroCrew, the **Research Studio/Conductor** session (agent `research-studio-conductor`) explains any step and drafts text for you to review; it cannot save, approve or run anything. Mentor reviews and bounded model runs need an advertised model and your approval of each exact plan.

<!-- BEGIN GENERATED from ui/presentation.mjs TUTORIAL. Edit the source, then run: python tools/tutorial_doc.py --write -->

## Reference: the guided tour

The app shows these 6 steps in the tour dialog. On first run a banner offers it (**Take the guided tour** or **Skip tour**). **Close** keeps your place and the banner then offers **Resume the tour**; How it works can restart it at any time.

### Step 1 of 6: Start with one answerable question

Create a small test project. Name the study, write the question and choose the method closest to the work you want to do. You can practise without a model.

> Example: How does sample size affect the variability of sample means?

Where: ＋ New project in the sidebar, or Create your first project on the welcome page. The step's button: **Open workspace**.

### Step 2 of 6: Make your own first attempt

In Learn by doing, read the current checkpoint and write your reasoning. Save my attempt creates a research record; typing alone does not.

> Then run a structural check or prepare a mentor review. A structural check checks record shape, not scientific correctness.

Where: Learn by doing in the sidebar, then the Your attempt card. The step's button: **Open Learn by doing**.

### Step 3 of 6: Keep sources and support distinct

Add source identity in Evidence. If you have permission to import a document, use Documents & review to inspect passages. Record why the evidence supports or challenges a claim.

> A source entry or an imported file does not mean the source has been read or the claim verified.

Where: Evidence and Documents & review, under The investigation in the sidebar. The step's button: **Open Evidence**.

### Step 4 of 6: Choose a method before running it

Read the relevant method, decide what you will measure and review the experiment inputs. Start with the fixed sampling or Iris study when practising.

> Opening a form only prepares work. A run starts only after you review and approve its exact plan.

Where: Methods and Experiments in the sidebar. Every plan opens an approval dialog before anything runs. The step's button: **Open Experiments**.

### Step 5 of 6: Review the outcome and its limits

Research runs shows completed, failed and uncertain work. Inspect the actual records before using a result. A cancellation request is not proof that execution stopped.

> For model work, choose a currently advertised model and a small call, time and output budget. Availability in the list is not proof that its provider is ready.

Where: Research runs in the sidebar. Pause, Resume and Cancel sit on each run card. The step's button: **Open Research runs**.

### Step 6 of 6: Write, save and preserve your work

Draft a manuscript section, link the inspected evidence, explain limitations and save the revision. Export when you are ready to keep or share a copy.

> Before closing or reloading, save your work or export Unsaved drafts. A draft recovery file is different from a project export or a full backup.

Where: Manuscript in the sidebar. Save section revision keeps the text; Export research bundle downloads a copy. The step's button: **Open Manuscript**.

## Reference: How it works

1. **Create a project and frame the question.** Choose a method pack and write what you want to find out. Editing the question later makes affected reviews and approvals stale.
2. **Choose how you will work.** Learn by doing asks you to write and revise your own attempt. Assisted and autonomous modes can produce provisional agent work; they do not award learning credit.
3. **Gather and inspect evidence.** Add a bibliographic source in Evidence. Import a document only when you have rights to use it, then inspect exact passages and record what they do or do not support.
4. **Pick a method and make an attempt.** Methods explain procedures. In Learn by doing, read the checkpoint, save your reasoning, request a structural or mentor review, revise and explicitly advance.
5. **Approve any run and inspect its result.** Experiments and research runs show exact inputs, model, time and call limits before they start. Choose a model advertised by KiroCrew, approve the plan, then inspect Runs for completed, failed or uncertain work. Cancellation must be confirmed there.
6. **Explain limits, write and preserve.** Link claims to inspected evidence and run records. Draft a manuscript, review its limitations, save a revision and export only when you choose. Exports and backups have different purposes.

## Reference: tooltips

Hover a control, or reach it with Tab, to see this text. Escape hides it. Screen readers read it as the control's description.

| Control | What it does |
|---|---|
| Projects picker (sidebar) | Switch between your saved projects. Unsaved text in this tab is kept per project; nothing is copied between projects. |
| Edit project details (sidebar) | Rename the project or revise its research question. A changed question makes affected reviews and approvals stale; earlier records stay in history. |
| Jump to (magnifier, sidebar and top bar) | Search views and project names, then go there. Shortcut: Alt+/. Searching never changes a record. |
| Appearance (sidebar) | Switch between light and dark. To follow the system or KiroCrew appearance again, use How it works. |
| How it works and the help icon | Open How it works: the six-step path, the guided tour, keyboard shortcuts and what happens to unsaved text. |
| Menu button (narrow screens) | Show or hide the project picker and the list of views. Escape closes it. |
| Unsaved drafts (top bar) | Text you typed but have not saved. Review it, download a private copy or discard it. Drafts last only while this tab stays open. |
| Focus mode (top bar) | Hide the side panels to concentrate on the current task. Your mode, drafts and approvals do not change. |
| Working mode (page header) | Learn by doing: you write and revise your own attempts. Assisted and Autonomous: agents can draft work, which never earns learning credit. Changing mode does not start or stop a run. |
| Skip tour (tour banner and tour dialog) | Hide the tour invitation. Start it again at any time from How it works. |
| Read the explanation (Learn by doing) | Show the explanation for this checkpoint. Reading it is recorded as assistance. |
| Give me one small step (Learn by doing) | Show one small next step. Hints are recorded as assistance, so they never count as independent work. |
| Study a worked example (Learn by doing) | Show a worked example of a similar task. Recorded as assistance. |
| Run structural check (Learn by doing) | Check that your saved attempt has the expected parts. It checks structure only, not whether the reasoning is right. |
| Ask the mentor to evaluate (Learn by doing) | Prepare a model review of your saved attempt. You choose the model and limits, then approve the exact plan before any call. Feedback is provisional. |
| Record an external review (Learn by doing) | Record feedback a person gave you against this checkpoint's criteria, with their name or role. |
| Search Crossref metadata (Evidence) | Plan a Crossref metadata search. It is off unless the operator sets RESEARCH_STUDIO_ALLOW_CROSSREF=1 before start, and then runs only after you approve the exact plan. It returns metadata, not full texts. |
| Link a claim to evidence (Evidence) | Write a claim and select the sources and runs that bear on it. Linking a record does not mean it supports the claim. |
| Record correction / retraction status (Evidence) | Record that a source was corrected or retracted. Older versions are kept; later learning gates and approvals become stale. |
| Request evidence triage (Evidence) | Plan one bounded model call that judges whether the linked evidence supports, contradicts or is insufficient for this claim. You approve the plan first. |
| Record a screening decision (Documents & review) | Record whether a source meets the reviewed protocol's inclusion criteria. Decisions become stale when the protocol changes. |
| Review claim support (Documents & review) | Record your own judgment of whether an exact passage supports a claim. The app never infers support for you. |
| Record a non-computational investigation (Methods) | Record a proof, screening record, qualitative analysis or replication observation that needs no computation. |
| Create a capability request (Methods) | Ask for a tool, dataset, expert review or resource you are missing. Nothing is installed or bought automatically. |
| Plan the Iris study (Experiments) | Plan the fixed Iris reproducibility study on real historical data. The plan shows the exact inputs; nothing runs until you approve it. |
| Prepare a container experiment (Experiments) | Prepare your own Python code for a local Docker image with no network and strict limits. Needs Docker and a reviewed image ID; it never falls back to running code in the gateway. |
| Plan an evidence-producing campaign (Research runs) | Plan an investigation that searches, synthesises and criticises within fixed call, time and round limits. Available in Autonomous mode. |
| Plan a synthesis workflow (Research runs) | Plan a bounded model workflow with a call budget and time limit. You approve the exact plan before it starts. Available in Autonomous mode. |
| Pause after current step (run card) | Ask the run to pause at the next safe step boundary. The step in progress finishes first. |
| Resume approved run (run card) | Continue a paused run within the limits you already approved. |
| Cancel (run card) | Request a stop. Until the run reports that it stopped, treat it as uncertain and check Research runs. |
| Resolve uncertain execution (run card) | Record that you checked an interrupted run and confirmed it is no longer executing. The app cannot probe the remote process for you. |
| Request an evidence-linked draft (Manuscript) | Ask a model for a provisional draft of one section from approved evidence. It is recorded as assistance and never adopted automatically. |
| Check provenance links (Manuscript) | Check that the claims and runs your sections cite exist and are current. It does not judge the writing. |
| Preview this draft (Manuscript) | Show the unsaved section text as it will read. Previewing does not save or publish anything. |
| Export research bundle (Manuscript and Data & recovery) | Download a research bundle with the manuscript, records and reproducibility files. Learner records and full-text passages are left out. |
| Export private archive (Manuscript and Data & recovery) | Download a private archive that also holds learner records and passages. Keep it private; it is not a full backup. |
| Export safe HTML manuscript (Data & recovery) | Download the manuscript as escaped, script-free HTML for reading or printing. |
| Record a venue checklist (Manuscript) | Record a venue's scope, review, fees and AI policy from its official pages. Nothing is submitted. |
| Review and adopt this draft (Manuscript) | Review a model draft and, if you accept it, save it as a new section revision with your reasons. |
| Record an independent-task review (Foundations & practice) | Record a reviewed attempt at an unseen task. Conditions are self-declared; the app does not certify competence. |
| Review practice across my projects (Foundations & practice) | Summarise practice outcomes across projects. It reports observations, not a readiness score. |
| Request a hint (Foundations & practice) | Show a hint for this practice task. It is recorded as assistance. |
| Show solution; record assistance (Foundations & practice) | Reveal the worked solution. The task is then recorded as assisted. |
| Withdraw this task (Foundations & practice) | Withdraw the current practice task without an outcome. It stays in your history. |
| Write a candidate (Improve the harness) | Write your own evidence-triage prompt, linked to the failures it should fix. Saving it does not deploy it. |
| Ask for a candidate (Improve the harness) | Plan one model call that proposes a candidate prompt from recorded failures. It cannot change the active prompt. |
| Roll back active candidate (Improve the harness) | Restore the previous evidence-triage prompt for this project, with a recorded reason. |
| Plan a repeated baseline/candidate evaluation (Improve the harness) | Plan a repeated comparison of the baseline and this candidate on public and independent challenge cases. |
| Review promotion (Improve the harness) | Review this exact candidate and approve it as a canary for this project only. |
| Create a challenge suite (Improve the harness) | Freeze an operator-authored set of independent challenge cases before any comparison uses it. |
| Refresh health checks (Activity & diagnostics) | Re-read the controller's health checks. It changes nothing. |
| Import a private archive (Activity and Data & recovery) | Import a private project archive as inert history. No approvals, active jobs or learning credit are restored. |
| Record a reflection or next action / Add a note | Record a research decision, reflection, setback or next action. |
| Archive this project (Data & recovery) | Make the project read-only and hide it from active work. You can restore it later. |
| Restore archived project (Data & recovery) | Make an archived project editable again. |
| Preview permanent erasure (Data & recovery) | Show exactly what permanent erasure would delete. Nothing is deleted until you confirm with the exact title. |
| Preview archived projects older than 90 days (Data & recovery) | List archived projects past the 90-day retention window. It is a preview; nothing is deleted. |
| Adopt selected historical records (Data & recovery) | Copy chosen imported records into this project as history. They grant no approvals or learning credit. |

## Reference: field help

Shown under **Help:** beside these form fields.

| Field | Help |
|---|---|
| title | Use a short name you can recognise in the project picker. This is separate from the research question. |
| question | Ask one answerable question. Say what you will compare or measure. Changing it later makes affected reviews and approvals stale. |
| method | Choose the procedure that fits your question. The method pack supplies guidance; choosing it does not run an experiment. |
| model | Choose an exact model currently advertised by KiroCrew. Auto lets Kiro choose per task; it is not the host default. This selection does not test access or start a model call. |
| max_calls | The maximum number of model calls allowed by this plan. Start small; the plan may finish before using them all. |
| seconds | The elapsed-time ceiling in seconds. Review the final plan for the actual allowed limits. |
| tokens | The output-token ceiling for each model call. Longer output can take more time; this is not an input-context limit or a quality score. |
| model (standalone controller) | The standalone controller offers Auto only and cannot list KiroCrew models. Auto lets Kiro choose per task; it is not the host default. Open the app in KiroCrew to choose an advertised model. This selection does not start a call. |

<!-- END GENERATED -->
