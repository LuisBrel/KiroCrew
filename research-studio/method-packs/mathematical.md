# Mathematical and theoretical research: precise statements and justified steps

## Identify what is being claimed

Begin with definitions, the domain of every variable and the exact proposition. Write quantifiers explicitly: “for every”, “there exists”, and the conditions under which an implication is claimed. An example illustrates a statement; it does not prove a universal statement. A numerical calculation can suggest a conjecture but does not establish it over an infinite domain.

Record why the question matters and what would constitute a contribution. Theoretical work can include a new theorem, sharper bound, counterexample, equivalence, simplification or connection. Novelty is not established by an agent saying it has not seen the result. Search related statements, alternative terminology and known special cases, preserving the sources and uncertainty of the novelty assessment.

## Establish prerequisites without hiding the argument

List the definitions and results the proof needs. For each formula, explain the symbols, purpose and conditions. Choose small prerequisite exercises before introducing a technique the learner cannot yet use. Use the given → method → substitution/derivation → justification → check format. Do not skip algebraic transformations that conceal the first error.

Separate an accepted lemma from a lemma still requiring proof. A reference must actually establish the needed statement with compatible assumptions. If a cited theorem requires continuity or compactness, verify that condition before applying it. Repeating a familiar theorem name is not a substitute for checking its hypotheses.

## Develop and test a proof plan

Try small examples, boundary cases, degenerate inputs and plausible counterexamples. These can reveal a false statement before a long proof is attempted. Then choose an appropriate strategy: direct proof, contradiction, contrapositive, induction, construction, reduction or another justified method. State the intended invariant or inductive hypothesis precisely.

Write intermediate claims as obligations. Mark each as proved, cited, computationally checked or unresolved. Preserve failed approaches with the reason they failed. A failed construction can motivate a refined conjecture. Do not silently change the theorem midway through the argument to match what was proved.

## Worked example: repair a false universal claim

Consider “for every real x, x² > 0”. Test x=0. Substitution gives 0²=0; the strict inequality 0>0 is false. One counterexample refutes the universal claim. The repaired statement “for every real x, x²≥0” is different.

To justify the repair, consider x≥0 and x<0. In the first case, the product of two nonnegative numbers is nonnegative. In the second, write x=−a with a>0; then x²=(−a)(−a)=a²>0. The proof covers both cases. A list of a thousand nonzero numerical examples would never address the omitted zero case. An informal computation also needs the agreed properties of real arithmetic.

## Verification and formal tools

Have a separate reviewer check definitions, quantifiers, implicit assumptions and every nontrivial inference. Ask whether a claimed bound changes at an endpoint, whether induction establishes the correct base case, and whether a rearrangement divides by a possibly zero quantity. Dimensional or asymptotic checks can catch mistakes in applied theory but are not proofs by themselves.

A proof assistant such as Lean can check a formalized statement when the toolchain, imports and proof are actually executed. The app currently records proof artifacts; it does not claim that arbitrary informal prose has been formally verified. Formalization can prove the wrong specification, so compare the formal statement with the intended theorem and report trusted axioms and dependencies. Missing tools should generate a capability request, not a fabricated “Lean passed” result.

## Teaching and defense

Let the learner propose the statement and proof strategy, then ask for the next justified step. Use hints that expose a missing condition rather than immediately supplying the proof. Identify the first invalid inference and continue from the last correct line. After revision, test transfer with a changed domain or quantifier.

The final record should contain the precise statement, definitions, prerequisite lemmas, proof, counterexample searches, computational checks distinctly labeled, source map, reviewer comments and unresolved obligations. A theorem is not “proved by consensus” among agents. Advanced work needs qualified domain criticism, and novelty or correctness should remain qualified wherever the evidence is incomplete.

Reading: https://lean-lang.org/theorem_proving_in_lean4/ ; https://github.com/leanprover-community/mathlib4 ; https://book.the-turing-way.org/
