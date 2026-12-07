"""Short, authored method references for Tutor explanation turns.

The regular Study excerpt supplies the lesson text. These references add
decision rules and validity checks without depending on authoring-side cards.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class _Method:
    sections: tuple[str, ...]
    signal: re.Pattern[str]
    guidance: str
    section_signal: re.Pattern[str] | None = None


def _method(sections: str, signal: str, guidance: str, *, section_signal: str = "") -> _Method:
    return _Method(tuple(sections.split()), re.compile(r"\b(?:" + signal + r")\b"), guidance,
                   re.compile(section_signal) if section_signal else None)


_STATISTICS = (
    _method(
        "S0.1", r"arithmetic mean|weighted average|(?:recover|find) (?:a |the )?(?:missing|unknown) (?:observation|data value)",
        "Observations and averages. Count the observations, keeping repeated values. Find the mean by dividing "
        "their sum by the positive count. With a frequency table, multiply each value by its frequency and "
        "divide the summed products by the total frequency. To recover one missing observation, multiply the "
        "mean by the total count and subtract the sum of the known observations. If several values are missing, "
        "the mean gives their sum. Check the original sum and keep the original measurement units.",
    ),
    _method(
        "S0.4", r"z scores?|standard scores?|standardi[sz](?:e|ing|ation)|average and spread",
        "Average, spread and standard scores. Central values and standard deviation use the measurement's units. "
        "Variance uses squared units. Use the stated population or sample convention when computing variance. "
        "For positive standard deviation σ, the standard score z=(x−μ)/σ counts standard deviations from the "
        "mean μ. Recover x=μ+zσ and verify the sign against whether x is above or below the mean. At σ=0 all "
        "values coincide and z is undefined. Standardizing values does not establish a normal distribution.",
    ),
    _method(
        "", r"(?:which|what) (?:probability )?(?:distribution|model)|choose (?:a |the )?distribution|distribution (?:choice|selection)",
        "Distribution choice. Identify what X records and what stops the experiment. Fixed number of independent binary "
        "trials with constant p gives a binomial count. Stopping at success r gives a negative binomial count. Fixed draws "
        "without replacement from a finite population give hypergeometric counts. Fixed independent draws into several "
        "categories give joint multinomial counts. In a homogeneous Poisson process, use Poisson for a count by time t, "
        "exponential for time to the next event and Erlang for time to event r. Obtain missing parameters from the setup, "
        "for example convert the stated mean interarrival time to a rate by taking its reciprocal.",
    ),
    _method(
        "s-1-1 S0.2", r"equally likely|sample space|addition rule|inclusion exclusion|complements?|overlapping events",
        "Events and complements. Define the outcome space and target event. For equally likely outcomes, divide target count "
        "by total count using the same outcome convention. With unequal weights, add the probabilities of the target "
        "outcomes. For an overlapping union subtract the shared probability once. For at least one, identify the no-event "
        "case and subtract its probability from 1. Multiply probabilities of independent events or use conditional "
        "probabilities along a path. To recover a missing event or overlap probability from P(A∪B)=P(A)+P(B)−P(A∩B), "
        "rearrange for the unknown term and verify all probabilities stay in [0,1].",
    ),
    _method(
        "s-1-2 S0.3", r"permutations?|combinations?|multisets?|counting (?:rules|methods|choices)|order (?:matters|irrelevant)|"
        r"ordered and unordered|how many (?:ways|arrangements|hands|teams)",
        "Counting. Read n as pool size and k as draw count. Ordered with repeats gives n^k, ordered without repeats "
        "gives n!/(n-k)!, unordered without repeats gives choose(n,k), and unordered with repeats gives choose(n+k-1,k) "
        "for n≥1. Check whether interchanging two positions changes the outcome. Without repeats k>n gives zero "
        "choices. Each unordered set of k distinct items has k! orderings. With repeats, the number of ordered "
        "sequences varies by multiplicities, so weight each multiset accordingly when the sequences are equally likely.",
    ),
    _method(
        "s-1-3 S0.6", r"conditional probabilit(?:y|ies)|tree diagram|probability tree|multiplication rule|total probability|given that",
        "Conditional probability. For P(A|B) restrict to B and divide the overlap P(A∩B) by P(B), which must be "
        "positive. Get the overlap from a table cell, a path or a conditional times its starting probability. For "
        "stages, multiply along each path and add disjoint paths that satisfy the target. Without replacement update "
        "the remaining numerator and denominator at each branch. If the denominator is missing, sum every disjoint "
        "path into B. Define the direction of the conditional before substituting.",
    ),
    _method(
        "s-1-4", r"bayes(?:ian)?|base rates?|false positives?|false negatives?|specificity|sensitivity|"
        r"posterior (?:conditional|probabilit(?:y|ies))|(?:overall )?(?:defect|fault) rates?",
        "Bayes' rule. Use it when the evidence rate given a cause and the cause's base rate are known, and the target "
        "reverses that conditional. Multiply the prior and the likelihood for each mutually exclusive, exhaustive "
        "cause, then divide the target product by their sum. For a test, take sensitivity as P(+|condition) and "
        "use 1−specificity for P(+|no condition). A natural-frequency table or tree gives the same ratio. "
        "A zero total evidence probability leaves the event conditional undefined. "
        "To recover an implied prior P(A) or likelihood from a given posterior, set up the Bayes ratio equation "
        "and check that all probabilities sum to 1.",
    ),
    _method(
        "s-2-1 S0.5", r"probability (?:mass|density) function|cumulative distribution function|pmfs?|pdfs?|cdfs?|discrete (?:and|or) continuous|"
        r"normaliz(?:ation|ing) constant|normalis(?:ation|ing) constant|missing probability|point probability|density value",
        "PMF, PDF and CDF. Get support from the observation rule or piecewise definition. Find a missing mass or "
        "normalizing constant by setting the total sum or integral to 1 and checking nonnegativity. Sum discrete "
        "masses for an event. Integrate continuous density over the event. A density can exceed 1 and its point "
        "probabilities are zero. In a point-versus-interval comparison, state both cases: positive interval "
        "mass makes the interval probability larger, and zero interval mass makes both probabilities zero. "
        "F(b)−F(a) gives P(a<X≤b); include the lower endpoint using F(a−) and use jumps "
        "for point masses. A q quantile for 0<q<1 is inf{x : F(x)≥q}; take the first value reaching q for a discrete step CDF.",
    ),
    _method(
        "s-2-2", r"original image|preimages?|possible values of (?:x|a random variable)|range of (?:x|a random variable)",
        "Range and preimage. List or characterize the elementary outcomes and apply X to determine its possible "
        "values. For X=y or X in a set, find all outcomes that map there and add their probabilities. Ordered "
        "tuples can remain distinct even when they produce the same value. For a transformed continuous variable, "
        "first solve the event in terms of the original variable and include every support branch.",
    ),
    _method(
        "s-2-3", r"binomial(?: distribution)?|fixed (?:number of )?trials|bernoulli(?: trials?)?|"
        r"how many (?:trials|attempts).{0,80}?at least one|(?:exactly|at least|at most) \d+ successes",
        "Binomial. Require fixed n, independent binary trials and constant success probability p. In a worked "
        "boundary example, explicitly state the certain count right beside the recovered parameters: with "
        "p=1 write P(X=n)=1 using the actual value of n, and with p=0 write P(X=0)=1. One trial is Bernoulli. "
        "Recover p from the mean divided by known n>0, or from the complement of the trial failure "
        "rate. With p>0, divide the mean by p to recover n and require an admissible integer. At p=0, "
        "a positive mean is impossible and a zero mean leaves n unknown. Without n or p, the mean supplies "
        "the product np. For recovery from positive mean μ and variance v, first require 0≤v<μ. At v=μ>0 "
        "the algebra gives p=0, so np=0 for every finite n. No infinite n is an admissible binomial parameter, "
        "even if a family of finite binomials has a limit. Negative v or v>μ is "
        "also impossible. After the variance check compute p=1−v/μ and n=μ/p. Require positive integer n "
        "without rounding and verify both moments. At v=0<μ, p=1 and n=μ, so μ itself must be a positive "
        "integer. With p=0 and μ=0, X is identically zero, v=0 and n is unidentifiable. "
        "Use choose(n,k) p^k (1−p)^(n−k) for exactly "
        "k, sum through k for at most k, and use 1−P(X≤k−1) for at least k. For at least one use "
        "1−(1−p)^n. For a minimum n and target q in (0,1), take the ceiling of log(1−q)/log(1−p) when "
        "0<p<1, then verify adjacent integers. For p=0 a positive target is impossible. For p=1 one trial "
        "suffices. For q=1 no finite n suffices when p<1. Fixed finite draws without replacement call for "
        "a hypergeometric model when those draws are uniformly random.",
    ),
    _method(
        "s-2-4", r"poisson(?: process| distribution)?|exponential (?:waiting|distribution)|waiting time (?:until|to) (?:the )?next|"
        r"memoryless(?:ness)?|events per (?:minute|hour|day|second|interval)|interarrival times?",
        "Poisson and exponential. For a homogeneous Poisson process with rate λ per unit time and duration t in "
        "matching units, count events using Poisson mean λt. Solve for λ by dividing an expected count by its "
        "window length. Use 1−P(N≤k−1) for at least k. The wait to the next arrival has survival P(T>t)=exp(−λt) "
        "and mean 1/λ for λ>0. To find a wait threshold, invert the survival or CDF with the requested tail. "
        "Memorylessness gives the extra wait beyond time s conditional on the event still pending. Changing rates "
        "or dependent arrivals require checking the process model.",
    ),
    _method(
        "s-2-5", r"normally distributed|normal distribution|normal quantiles?|normal approximation|"
        r"standard normal|bell curve|gaussian",
        "Normal distribution. Read μ and the standard deviation σ, or take the square root of the given variance. "
        "For σ>0 standardize x to (x−μ)/σ. Use a left-tail CDF, its complement for a right tail, or the "
        "difference of two CDF values. For a top-q cutoff take the (1−q) standard normal quantile and "
        "undo standardization. For independent normal sums add means and variances, then take the square root "
        "for the sum's SD. For correlated jointly normal variables include covariance terms. If using a normal "
        "approximation for an integer count, check approximation quality and consider continuity correction.",
    ),
    _method(
        "s-2-6", r"negative binomial(?: distribution)?|geometric distribution|(?:trials|failures) (?:before|until) (?:the )?\w+(?: \w+)? success",
        "Negative binomial. For independent binary trials with constant p>0, fix a target of r successes. "
        "Translate total trials T into failures X=T−r. The final trial is a success, so P(X=x) uses "
        "choose(x+r−1,r−1)(1−p)^x p^r for x≥0. For a CDF, P(T≤t)=P(at least r successes in the first "
        "t trials), a binomial tail. The geometric case has r=1. Verify whether the course or software counts "
        "all trials or only failures. If p=0 the success target is never reached.",
    ),
    _method(
        "s-2-7", r"multinomial(?: distribution)?|joint tall(?:y|ies)|counts in (?:several|multiple|three) categories",
        "Multinomial. Use for n independent trials with the same probabilities over mutually exclusive, exhaustive "
        "categories. Fill in a missing p_i or count from the corresponding total, 1 or n. Check both totals and "
        "all entries. Multiply the multinomial coefficient by the product of p_i^x_i. If asked about only "
        "one category, combine all others into its complement and use the binomial marginal. Counts "
        "share a fixed total and Cov(X_i,X_j)=−n p_i p_j for different categories.",
    ),
    _method(
        "s-2-8", r"erlang|gamma distribution|shape and (?:rate|scale)|(?:waiting |wait |time )to (?:the )?\w+(?: \w+)? event",
        "Erlang and gamma. For time T_r to arrival r in a homogeneous Poisson process, shape is r and rate "
        "is λ. Use P(T_r≤t)=P(N(t)≥r) and P(T_r>t)=P(N(t)≤r−1) to calculate with Poisson counts. "
        "For gamma in general, shape α>0 and rate β>0 give mean α/β and variance α/β². If mean m and "
        "variance v determine the parameters, rate is m/v and shape is m²/v, with m,v>0. Scale is 1/β. "
        "A general noninteger shape calls for the gamma CDF, while shape 1 gives the exponential.",
    ),
    _method(
        "s-3-1", r"joint (?:distribution|density|pmf|pdf|table|probability table)|marginals?|region probability|"
        r"double integral|two way table|binary table",
        "Joint, marginal and conditional quantities. Use the specified joint support, with zero mass or density "
        "outside it. For a marginal, add along the other variable or integrate it out over the allowed slice. "
        "For a conditional, divide the joint row, column or density slice by its conditioning marginal where "
        "positive. Fill missing cells from marginal totals and the grand total of 1. Independence requires the "
        "joint to equal the product of the marginals, in every cell for a table. For a region probability, "
        "intersect the region with the support before summing or integrating.",
    ),
    _method(
        "s-3-2", r"(?:multivariate )?hypergeometric(?: distribution)?|"
        r"(?:draw|draws|sample|sampling) without replacement.{0,80}?(?:successes|categories|defects|defective|population)|"
        r"(?:marked|defective|uniformly) without replacement",
        "Hypergeometric. For a uniform size-n sample from N finite items without replacement, divide "
        "the product of within-category choices choose(N_i,x_i) by choose(N,n). Get a missing category total "
        "from the population size or a missing draw count from n. Counts across disjoint exhaustive categories "
        "sum to the fixed number of draws, with or without replacement. In the without-replacement model, "
        "a count above its category size is also impossible. For a single target "
        "category combine the others, or use a conditional tree for a small ordered draw. If solving for "
        "an unknown population count, keep every feasible integer solution.",
    ),
    _method(
        "s-3-3", r"(?:bivariate|multivariate|jointly|joint) (?:normal|gaussian)(?: distribution)?|covariance matrix",
        "Joint normal. Form the mean vector and covariance matrix. Convert correlation to covariance using "
        "ρσ_Xσ_Y and read diagonal entries as variances. Conditioning X on Y=y with Var(Y)>0 shifts "
        "the mean by Cov(X,Y)(y−μ_Y)/Var(Y) and removes Cov(X,Y)^2/Var(Y) from Var(X). A full joint "
        "density requires positive definite covariance. A singular covariance can describe a degenerate "
        "distribution. Zero cross-covariance implies independence under joint normality. Normal marginals alone "
        "leave joint normality undetermined.",
    ),
    _method(
        "s-3-4", r"conditional (?:distributions?|densit(?:y|ies)|pmfs?|pdfs?)|independent random variables|"
        r"(?:are|whether) (?:the )?(?:variables|x and y).{0,50}?independent|"
        r"factor(?:i[sz]e|i[sz]ation) of (?:a |the )?joint",
        "Random-variable independence. Compute both marginals. Compare their product with the joint PMF at every "
        "cell, or with the joint PDF almost everywhere including off-support zeros. One unequal cell or a "
        "positive-measure mismatch suffices for dependence. Equivalently compare all defined conditional "
        "distributions to the corresponding marginal. Use marginal totals to fill missing table cells. For "
        "continuous examples, a boundary or single density value need not affect probabilities.",
    ),
    _method(
        "s-3-5", r"independence and causal(?:ity|ion)|independent events?|stochastic independence|pairwise independence|"
        r"mutual independence|disjoint events?|confounding|causal(?:ity|ion)",
        "Events and independence. Compute P(A), P(B) and P(A∩B), then compare the intersection with "
        "P(A)P(B). When P(B)>0, compare P(A|B) with P(A) as an equivalent check. Two disjoint events of "
        "positive probability are dependent. For three events, mutual independence requires all pair tests "
        "and the triple product test. For a dataset, sampling variation affects observed counts. A causal "
        "claim needs a design or assumptions that account for confounding.",
    ),
    _method(
        "s-4-1", r"expected (?:value|profit|payoff)|conditional expectation|linearity of expectation|expected return|"
        r"expectation of|arithmetic mean|weighted (?:mean|average)",
        "Expectation. Identify the outcome, its units and weights. Sum g(x)P(X=x) or integrate g(x)f(x) on the "
        "support when the expectation exists. For E[X|Y=y] obtain the conditional distribution and average within "
        "it. For totals and counts, linearity lets you add component or indicator expectations even with "
        "dependence. The expectation of a nonlinear function generally requires averaging the transformed outcomes. "
        "To recover a missing outcome value or probability weight from a known E[X], set the weighted sum equal to "
        "E[X] alongside ΣP(X=x)=1 and verify nonnegativity.",
    ),
    _method(
        "s-4-2", r"covariance|(?:pearson )?correlation(?: coefficient)?|moment generating functions?|mgf|"
        r"variance of (?:a |the )?(?:sum|difference|linear combination)|"
        r"raw moments?|second moments?",
        "Variance, covariance and MGFs. Use E[X²]−E[X]² for variance and E[XY]−E[X]E[Y] for covariance, "
        "including the correct joint weights in E[XY]. For Var(aX+bY), add a²Var(X), b²Var(Y) and "
        "2ab Cov(X,Y). Pearson correlation divides covariance by both SDs and lies in [−1,1] when both SDs "
        "are finite and positive. Independence implies zero covariance with finite second moments. Zero covariance "
        "establishes only that the variables are uncorrelated in a general joint model. Given an MGF finite "
        "around zero, differentiate r times and evaluate at zero for the r-th raw moment. An independent "
        "sum allows multiplication of those MGFs. Use the distribution directly if its MGF does not exist near zero. "
        "To recover a missing second moment E[X²] from Var(X) and E[X], use E[X²]=Var(X)+(E[X])² and verify ≥0.",
    ),
    _method(
        "s-4-3", r"skewness|kurtosis|central moments?",
        "Skewness and kurtosis. State the existence condition with the qualitative skewness claim: the third "
        "absolute central moment must be finite and 0<σ<∞. Divide the third central moment by σ³. Rare large "
        "positive values suggest positive skewness, but a description of spikes alone leaves ordinary "
        "kurtosis relative to 3 unknown. For ordinary kurtosis use the fourth central moment divided by σ⁴ "
        "when the fourth moment is finite and 0<σ<∞. A normal distribution has ordinary kurtosis 3 and "
        "excess kurtosis 0. Subtract 3 to convert to excess. Kurtosis alone gives neither a universal "
        "tail ordering nor an outlier count. For sample estimates check the requested convention.",
    ),
    _method(
        "s-5-1", r"markov(?: s)? inequality|chebyshev|chernoff|tail bound|probability bound",
        "Tail bounds. With X≥0, mean and t>0, Markov bounds P(X≥t) by E[X]/t. With finite variance, "
        "Chebyshev bounds P(|X−μ|≥t) by σ²/t². For the upper tail P(X≥t) with a suitable MGF, "
        "minimize exp(−st)E[exp(sX)] over available s>0 (or take the infimum). A result at or above 1 is "
        "uninformative and can be capped at 1. Chebyshev follows by applying Markov to the squared deviation. "
        "If the exact law is given, compute its tail as a separate probability. "
        "To solve for a minimum threshold t or maximum allowed variance σ² from a target bound ε, rearrange E[X]/t≤ε "
        "or σ²/t²≤ε with t>0 and verify the resulting probability stays in (0,1].",
    ),
    _method(
        "s-5-2", r"law of large numbers|lln|long run average|chebyshev.{0,60}?sample (?:size|mean)|"
        r"sample size.{0,60}?(?:guarantee|chebyshev|bound)|variance by n|random variable repeated",
        "Law of large numbers. It describes sample means converging toward the population mean under suitable "
        "conditions, such as i.i.d. integrable observations. With finite variance and independent identical "
        "draws, Var(X̄)=σ²/n, so Chebyshev gives P(|X̄−μ|≥ε)≤σ²/(nε²). For a bound at most α, take "
        "n≥σ²/(αε²), round up and require n≥1. For Bernoulli observations with unknown p, use "
        "p(1−p)≤1/4 for a guaranteed sufficient n. The bound can overestimate the required sample size. "
        "Dependent observations require covariance terms. If every observation is the same random variable, "
        "their average equals that variable and has its original variance.",
    ),
    _method(
        "s-5-3", r"cauchy schwarz|jensen(?: s)? inequality|(?:convex|concave) function.{0,60}?expectation",
        "Cauchy–Schwarz and Jensen. For a product expectation with finite second moments, use "
        "|E[XY]|≤sqrt(E[X²]E[Y²]); recover a missing second moment from variance plus mean squared. "
        "For covariance apply it to centered variables. For convex g and existing expectations, "
        "g(E[X])≤E[g(X)]; switch the inequality for concave g. Collinearity almost surely describes "
        "Cauchy–Schwarz equality for nonzero variables. Strict convexity and a nonconstant X give strict Jensen "
        "inequality when the expectations are finite.",
    ),
    _method(
        "s-5-4", r"central limit theorem|clt|standard errors?|sampling distribution|sample mean|distribution of (?:a |the )?sum",
        "Central limit theorem. Identify population μ, population σ and independent sample size n under the "
        "classical i.i.d. finite positive variance conditions. A sample mean has center μ and SE σ/√n; "
        "a sum has center nμ and SD σ√n. Standardize the target using the appropriate center and spread. "
        "The normal result for independent normal observations is exact. With other observations the CLT "
        "is an approximation whose adequacy depends on the distribution and n. If σ is unknown, indicate "
        "when s estimates it and whether the requested inference calls for a t distribution. To meet an SE "
        "target e>0 with known σ, solve n≥(σ/e)² and round up.",
    ),
)

_METHODS = {
    "statistics": _STATISTICS,
    "python": (
        _method(
            "", r"independent (?:rerun|verification)|(?:verify|reproduce).{0,55}?from scratch",
            "Independent verification. Start from a clean environment and rerun the minimal source, with "
            "dependencies and inputs pinned or supplied. Provide the exact command and expected result or "
            "tolerance. Name only the artifacts the proposed verification needs, and avoid requiring "
            "materials for separate reviews.",
        ),
        _method(
            "s-4-1 py.p01.collections-and-mutability", r"shallow cop(?:y|ies)|deep cop(?:y|ies)|deepcopy|"
            r"nested lists?|list alias(?:es|ing)?|shared inner (?:list|object)|mutable objects?",
            "Assignment, shallow copy and deep copy. Draw names pointing to objects at the outer and inner "
            "levels. Assignment gives another name for the same object. list.copy() gives a new outer list with "
            "the same item references. Mutating a shared item is visible through every reference to it. Replacing "
            "a slot of the copied outer list updates that slot alone. Use deepcopy when the reachable mutable "
            "state should be copied recursively. Custom objects can define their own copying behavior, and memoization "
            "preserves internal sharing in the copied graph. Replay statements in order: resolve the object a "
            "subscript currently reaches before mutating it, and update just the relevant link on reassignment. "
            "Include untouched slots in a requested final list. Check identity with 'is' at each relevant level.",
        ),
        _method(
            "s-6-2 PY0.5 py.p00.debugging-discipline", r"tracebacks?|debugging|debug (?:this|the)|failing input",
            "Debugging. Start with one reproducible input, its expected output and the observed behavior. "
            "For an exception, read its type and message then locate the last relevant frame in your code. "
            "For a wrong result, trace values at the first state change where expected and actual disagree. "
            "Check the proposed fix with the original failing input and one adjacent boundary case. A passing "
            "example alone establishes behavior for that example.",
        ),
        _method(
            "s-8-2", r"iterators?|iterables?|lazy pipelines?|generator exhaustion|yield",
            "Iteration. Use a reusable container if later passes must see the same data. An iterable can provide "
            "an iterator using iter(). An iterator keeps progress, next() advances it and exhaustion raises "
            "StopIteration. A generator is a kind of iterator. Prefer lazy iteration for one-pass processing "
            "with bounded memory, provided downstream steps also avoid buffering the full input. Trace two next() "
            "calls and a second pass to check where data remains available.",
        ),
    ),
    "sql-databases": (
        _method(
            "s-3-1 SQL0.3", r"(?:left|inner|outer|right|full|cross|self) joins?|left join|not exists|exists (?:over|vs|versus)|"
            r"join multiplicity|one row (?:for each|per) customer|filter.{0,60}?in on versus where",
            "Joins and existence. Start by stating the intended output grain, such as one row per customer or "
            "one row per matching customer/order pair. INNER JOIN emits qualifying pairs. LEFT JOIN also emits "
            "a NULL-extended row for each left row with no ON match. Put a right-side eligibility condition in "
            "ON to keep unmatched left rows. WHERE is applied afterward and keeps only TRUE, so a right-side "
            "equality there drops NULL-extended rows. For a yes/no match use correlated EXISTS with the key "
            "and eligibility predicate. It preserves the multiplicity of the outer rows. DISTINCT deduplicates "
            "the whole projection and can merge different entities when their projected values match.",
        ),
        _method(
            "s-2-2 SQL0.5", r"three valued logic|is null|coalesce|null comparison|not in",
            "SQL NULL. With ordinary equality, a NULL operand produces UNKNOWN. WHERE retains TRUE rows. "
            "Test missingness with IS NULL, and use an explicit substitution with COALESCE only if the "
            "replacement means what the task requires. For an anti-match, a correlated NOT EXISTS avoids the "
            "UNKNOWN result a NULL on the right can create for NOT IN. Decide explicitly how to handle a "
            "missing outer key. Check one matching row, one nonmatching row and one missing value.",
        ),
        _method(
            "s-4-1 s-4-2", r"group by|having|grouping keys?|count null|aggregation grain",
            "SQL grouping. Set the intended output grain and choose grouping columns that uniquely express it. "
            "WHERE filters source rows. HAVING filters formed groups. COUNT(*) counts surviving rows and "
            "COUNT(col) counts rows whose col is known. After a LEFT JOIN, count a non-NULL right-side key "
            "to get zero for groups with no match. Check input join cardinality before relying on an aggregate.",
        ),
        _method(
            "s-5-2", r"window functions?|row number|dense rank|partition by|window frame",
            "SQL windows. Use GROUP BY for one result per group. Use a window to keep each input row and attach "
            "a per-partition result. For top rows, filter on ROW_NUMBER≤k with a deterministic tie-breaker to "
            "take up to k rows. RANK shares ranks and skips ranks after ties, and DENSE_RANK shares ranks without "
            "gaps. For running aggregates choose an explicit frame when peers could affect the result. "
            "Filter on window output in an outer query or CTE when the dialect requires it.",
        ),
    ),
    "german": (
        _method(
            "s-6-2 de.a2.grammar.two-way-prepositions", r"two way prepositions?|wechselpräposition\w*|"
            r"accusative or dative|dative or accusative|akkusativ oder dativ|dativ oder akkusativ",
            "German two-way prepositions. First check whether the preposition is a Wechselpräposition used "
            "spatially. Ask what that prepositional phrase contributes. A destination or resulting position "
            "takes accusative (das Buch auf den Tisch legen), and the place where the action happens takes "
            "dative, including movement within that place (im Park laufen). In a short recap, name the destination "
            "or resulting position as the accusative cue. Movement alone does not determine the case. Restore "
            "both exact sentences if requested and change only their blanks. Check noun gender and number. "
            "Fixed prepositions and idiomatic verb–preposition pairs have their own government.",
            section_signal=r"\b(?:artikel\b.{0,80}\b(?:unterscheid\w*|wechsel\w*)|"
                           r"(?:unterschied\w*|unterscheid\w*|wechsel\w*)\b.{0,80}\bartikel)\b",
        ),
        _method(
            "DE0.2 de.a1.grammar.present-tense-and-verb-second-order", r"verb second|verb position|word order|"
            r"wortstellung|satzstellung|verbzweitstellung|vorfeld|hauptsatz",
            "German word order. Identify the clause type and the finite verb. In a declarative main clause, "
            "one constituent occupies the position before the finite verb. That constituent may contain several "
            "words. In a yes/no question the finite verb typically comes first. In a basic subordinate clause "
            "introduced by weil or dass it typically comes last. For a separable verb or compound tense, "
            "track the finite verb and the remaining part of the verb bracket separately.",
        ),
        _method(
            "s-8-1 de.a2.grammar.perfect-tense-with-haben-and-sein", r"haben (?:or|oder) sein|sein (?:or|oder) haben|"
            r"perfect tense|perfekt",
            "German Perfekt. Form the participle and choose the auxiliary for the intended use of the verb. "
            "Haben is common with transitive and reflexive uses. Sein is common for intransitive changes of "
            "location or state and with sein, bleiben and werden. A verb can select different auxiliaries "
            "in different uses, and some verbs vary by region. Check the entry or a model sentence for the "
            "specific use. In a main clause the finite auxiliary and participle form the sentence bracket.",
        ),
        _method(
            "s-12-2", r"(?:mit|with) (?:weil|denn)|weil (?:und|oder|and|or|vs) denn|weil satz.{0,18}voran|"
            r"(?:weil|denn).{0,30}(?:ursache|folge|begründung)|(?:ursache|folge|begründung).{0,30}(?:weil|denn)|causal clauses?",
            "German cause and effect. Before joining clauses, identify which event explains the other by asking "
            "Warum? Put the reason in the weil-clause. Fronting that clause changes word order, not causal direction. "
            "For an ordinary integrated sentence in standard written German, place the finite verb last in the "
            "weil-clause and directly after the comma in the main clause when the weil-clause comes first. "
            "In a finite verb-final clause, join a separable prefix to the inflected verb as one final word: "
            "er ruft an becomes weil er anruft. Check that the entire conjugated form is at the end. "
            "With causal denn, put the reason in the following main clause and keep verb-second order. Retain the "
            "original agents and time words in each requested version. "
            "When the cause is clear, give the requested versions directly without speculating about a reverse "
            "reading. If an explanation needs to name the cause, use a noun phrase or a dass-clause. State an "
            "assumption only when the context leaves two genuinely plausible readings.",
        ),
        _method(
            "s-3-2", r"verb agreement|person und numerus|sein und haben",
            "German verb forms. Identify the grammatical subject's person and number for each finite verb. "
            "For a brief completion, pair each supplied subject with its person and number and give the "
            "meaning that selects the verb: sein for location or identity, haben for possession. Explain "
            "only the forms used in those sentences and leave other conjugations or word-order topics out. "
            "Verb is neuter in German: das finite Verb.",
            section_signal=r"\bergänz\w*\b.{0,25}\berklär\w*\b",
        ),
        _method(
            "s-10-2", r"modalverb\w*|modal verbs?|könnte(?:st|n|t)?",
            "German modal verbs. In a rewrite, preserve the original form of address unless asked to "
            "change register. A friendly suggestion can keep informal du. Keep meaning-bearing particles such as doch unless "
            "the learner asks to change them or their intended force. Check the visible rewrite for the particle "
            "before explaining it. The finite modal agrees with the subject. In an ordinary declarative main "
            "clause it takes second position and the dependent infinitive goes to the end. Keep any separable "
            "prefix attached to that infinitive. Name the exact finite form in the explanation, such as könntest with du. "
            "For one rewrite in a specified register, give just that version. Omit alternatives with another form of address.",
        ),
        _method(
            "s-4-1", r"fahrplan.{0,66}alltagsgespräch|(?:offizielle|umgangssprachliche) uhrzeit|uhrzeit.{0,32}aussprech\w*|"
            r"(?:spoken|formal|colloquial) time of day",
            "German clock time. If the learner asks how to say a displayed time, write the words for the "
            "official reading as well as the conversational equivalent. Read official time as hour + Uhr, followed by "
            "the minutes when nonzero. Check that conversational references to the next hour give the same time. "
            "Give the two requested forms. Add a regional alternative only when the learner asks for one, and "
            "identify it as regional. Preserve the time in both requested sentences.",
        ),
        _method(
            "s-5-2", r"akkusativobjekt|direktes objekt|direct object articles?",
            "German direct objects. In the exact sentence, identify what the verb takes as its direct object, "
            "then combine the required case with the noun's gender and number to choose the article. "
            "Check agreement in any grammar terms you introduce as well. Objekt and Akkusativobjekt are neuter.",
            section_signal=r"\bwarum\b.{0,65}\b(?:einen|eine|ein|den|die|das)\b",
        ),
        _method(
            "s-20-2", r"zur abstimmung|verbalstil.{0,45}abstimm\w*",
            "German voting language. In a concrete action phrase, preserve who starts, carries out or approves "
            "the action. Zur Abstimmung bringen says who initiates a vote. Say that whether the same person also "
            "votes is open, along with who else votes and what the result is. "
            "Give the causative über etwas abstimmen lassen as the meaning-preserving rewrite when the task allows it. "
            "Keep the source subject and the matter being voted on. Selber über etwas abstimmen assigns voting to "
            "that subject and belongs only in a contrast. Say what zustimmen asserts in its own sentence: "
            "the subject approves. Approval in itself says nothing about whether anyone called or held a vote "
            "or what its result was. Use the dative for the thing approved, as in dem Antrag zustimmen. "
            "Use zustimmen alone to explain that verb. If the learner asks for billigen too, give it its own "
            "complete example with the accusative, den Antrag billigen. Keep the two case frames separate.",
        ),
        _method(
            "s-30-1", r"indirekte wertung|nebenbedeutung|erstaunlich.{0,35}entwurf|"
            r"(?:neutral|respectful) rephras\w*",
            "German rewriting. Identify which modifier carries the insinuation. For a neutral rewrite, "
            "remove that modifier and keep the original evaluative adjective and scope. Check the finished "
            "sentence for newly added qualities or judgments. Give only the requested rewrite after the explanation.",
        ),
    ),
    "oop-functional-python": (
        _method(
            "", r"(?:weekly|daily) (?:habit|streak)|(?:current|longest|calendar) streak",
            "Calendar streak. Mark each bucket through the requested ending period as met or empty. Count "
            "each qualifying bucket once. Start the current count at the final counted bucket and walk "
            "backward until the first empty bucket. An empty final closed bucket makes the current count "
            "zero immediately. The longest streak is the largest run anywhere in the sequence. For example, "
            "met, met, empty has current 0 and longest 2. When a completion changes, recompute both counts "
            "on the same calendar and show before and after, unless the learner requests only one. Apply an "
            "open-period policy only when the learner gives one or leaves the status genuinely unresolved.",
        ),
        _method(
            "s-1-2 OOP0.3", r"inheritance|composition|delegation|method resolution order|formatter|subclass",
            "Inheritance, composition and delegation. Use inheritance for a subtype that can meet the base "
            "type's contract. For independently replaceable behavior, hold a collaborator or inject a callable "
            "and delegate the specific responsibility to it. A reference trace should show the receiver, "
            "method and selected implementation. For an unshadowed instance method, follow the class method "
            "resolution order, and start after the defining class when using super(). Verify the public result "
            "or a test double's observed call at the delegation boundary.",
        ),
    ),
    "artificial-intelligence": (
        _method(
            "s-4-2", r"breadth first search|bfs|uniform cost search|ucs|a star|admissible heuristic|consistent heuristic|"
            r"overestimat\w+.{0,60}?heuristic|heuristic.{0,60}?overestimat\w+",
            "Search. When comparing BFS and UCS on a supplied graph, start with each route and its total edge cost. "
            "Then give the two BFS cost statements together: equal positive edge costs guarantee that its "
            "minimum-hop route is cheapest. With unequal costs that same route may still be cheapest on a "
            "particular graph. State both even if the example already shows disagreement. UCS assumes "
            "nonnegative edge costs and tests for the goal when popping a lowest-cumulative-cost path. "
            "A goal on the queue can still be improved before that pop. "
            "A* pops the minimum g+h. An admissible h never "
            "overestimates remaining cost, and consistency supports closing graph states without reopening. "
            "With an admissible inconsistent heuristic, allow reopening on an improved g. State termination "
            "assumptions separately for infinite graphs. Check which path first reaches the goal and which goal "
            "path is first popped by the chosen queue.",
        ),
        _method(
            "", r"mdp|markov decision process|bellman|value iteration|policy iteration|discount factor|gamma",
            "MDPs and Bellman updates. State the state space S, actions A, transition probabilities P(s'|s,a), "
            "rewards R(s,a,s'), and discount factor γ in [0,1). Compute expected return for each action first, then "
            "take the max over actions for Bellman optimality V*(s) = max_a Σ P(s'|s,a)[R + γ V*(s')]. Distinguish "
            "policy evaluation (fixed π, linear system) from value iteration (max over actions). Verify convergence "
            "requires γ<1 or guaranteed termination.",
        ),
        _method(
            "", r"bayesian network|d[- ]?separation|markov blanket|gradient descent|loss function|bias variance|overfitting|regularization",
            "Probabilistic inference & ML optimization. In a Bayesian network, factorize the joint via parents "
            "P(X₁,…,Xₙ)=∏ P(Xᵢ|Pa(Xᵢ)) and check d-separation for conditional independence. For gradient-based "
            "optimization, track step size η, loss curvature, and train-vs-validation gap: high bias underfits both "
            "splits, whereas high variance overfits training data and responds to regularization or more data.",
        ),
    ),
    "computer-vision": (
        _method(
            "s-2-1 CV0.2", r"cross correlation|convolution|kernel (?:size|flip)|output (?:shape|length).{0,60}?stride",
            "Convolution and cross-correlation. Slide the kernel over the input and take a weighted sum. "
            "Cross-correlation uses stored kernel order, and convolution reverses it on each spatial axis "
            "under the same alignment. A kernel symmetric under reversal gives equal results with matching "
            "boundary handling on all windows. A particular window can yield equal weighted sums even for "
            "an asymmetric kernel. For one dimension, output length is floor((L+P_left+P_right−K_eff)/S)+1 "
            "when the effective kernel fits the padded input and stride S>0. With dilation D, K_eff=1+(K−1)D. "
            "Compute the dimensions separately and check the library's kernel convention.",
        ),
        _method(
            "", r"pinhole (?:camera|model)|axial depth|perspective projection",
            "Pinhole projection. Image vertical separation is the absolute difference of projected endpoint "
            "coordinates f_yY_i/Z_i, with Y_i and optical-axis depths Z_i in camera coordinates. For the "
            "same pose and focal length, apparent height scales inversely with the common endpoint depth. "
            "An image-plane tilt can preserve depth. If a tilt changes endpoint depths, project them "
            "separately. Off-axis position alone does not establish a depth difference.",
        ),
        _method(
            "", r"sobel|canny|gaussian filter|edge detection|homography|ransac|sift|orb|feature matching|calibration|intrinsics",
            "Filtering, edges, and geometry. Smooth noise with a Gaussian before gradient/Sobel finite differences; "
            "Canny adds non-maximum suppression and hysteresis thresholding. For 2D homography H (8 DoF, scale-invariant), "
            "each point correspondence gives 2 equations so 4 non-collinear pairs are required; use RANSAC to reject "
            "outlier matches and verify reprojection error on held-out inliers.",
        ),
    ),
    "cloud-computing": (
        _method(
            "", r"idempoten\w*|duplicate (?:event|invocation)|same (?:serverless )?event twice|exactly one logical",
            "Retries and logical outcomes. Give one design that stays correct when two invocations overlap. "
            "Use a stable event key and atomically claim it before doing the work, for example by creating "
            "or acquiring a leased record with a unique key. A repeat with a completed result reads it. A "
            "repeat with a live claim waits or returns pending. Let an expired claim be recovered and "
            "conditionally publish under the current claim owner's token. An atomic effect-and-receipt "
            "transaction is another option only if its unique or conditional write excludes a second commit. "
            "Distinguish one logical result from the number of invocations.",
        ),
        _method(
            "", r"query compute|read only dashboard|bigquery",
            "Read-only analytics. A dashboard consuming precomputed data needs read access to the authorized "
            "results. If it submits BigQuery queries itself, it also needs bigquery.jobs.create in the "
            "project running the jobs and read access to the required tables or authorized views. Keep "
            "ingestion and scheduled-write permissions with their respective identities.",
        ),
        _method(
            "", r"unversioned|training data version|run receipt|mlflow runs?|reproduc\w*.{0,40}?experiment",
            "Reproducible ML experiments. Pin the data snapshot or keep a durable immutable export, with "
            "the query or preparation steps. Record actual training, validation and evaluation split "
            "identities, random seeds, code version and runtime or dependency versions. Record the model "
            "settings, artifacts and metric definition. Compare scores on the same evaluation split and "
            "protocol. Equal accuracy can mask differences in another relevant criterion, such as minority "
            "class recall, when measured on the same examples.",
        ),
        _method(
            "s-1-1", r"iaas|paas|saas|serverless|cold starts?|always on service|first request latency",
            "Cloud deployment choices. Compare responsibilities for infrastructure, runtime, application and data. "
            "IaaS offers control of the guest OS, PaaS manages more of the deployment runtime, and event-driven "
            "serverless can bill by execution and scale down between requests. A latency-sensitive idle service "
            "needs cold and warm latency measurements, a realistic arrival pattern, and a cost comparison "
            "including any prewarming, storage, network or always-on compute. Confirm limits and responsibilities "
            "for the particular platform and workload.",
        ),
    ),
    "spanish": (
        _method(
            "s-1-1", r"usted|tuteo|voseo|formal (?:or|vs) informal|informal (?:or|vs) formal",
            "Spanish forms of address. Choose the form by relationship, setting and local convention. Tú "
            "takes second-person singular forms such as puedes. Usted addresses the listener with third-person "
            "singular forms such as puede. Both can make a polite request, depending on wording and situation. "
            "Some regions favor vos with its own local verb forms, and use of usted varies even among acquaintances. "
            "Match the verb and associated pronouns to the chosen form.",
        ),
        _method(
            "s-7-1", r"gustar|(?:me|te|le|nos|les) gust[ae]\w*|sienten? el gusto|concordancia.{0,100}gusto",
            "Spanish gustar. The liked item (lo que le gusta a alguien) is the grammatical subject and "
            "controls the verb's number. The experiencer is an indirect object. When the learner changes "
            "only the experiencer from singular to plural, replace le with les while preserving the original "
            "liked items, verb agreement and negation. If both clauses were supplied, show both after the edit. "
            "Gently correct a learner who calls the person the subject. Use el complemento indirecto and "
            "la persona or las personas for the experiencer throughout, including headings and the plural "
            "follow-up. Phrase the plural follow-up as Si son varias personas. In that part, call what is liked "
            "los mismos sujetos or las cosas que les gustan. Check that you never label the liked items objetos.",
        ),
        _method(
            "s-18-2",
            r"(?:me|te|le|nos|les) alegra que|subjuntivo (?:de emoción|evaluativo)|evaluative subjunctive",
            "Spanish evaluative predicates. In Me alegra que, me is the unstressed experiencer "
            "object pronoun and the que-clause is the subject of alegra. Identify the embedded verb’s own grammatical "
            "subject separately. The evaluative construction selects subjunctive in the standard finite clause. Different "
            "participants do not by themselves determine the mood, and the evaluated event can be known or real.",
        ),
        _method(
            "s-10-1", r"(?:indefinido|pretérito).{0,110}(?:raíz|tilde|irregular)|(?:raíz|tilde).{0,80}pretérito|"
            r"strong preterites?|irregular preterites?",
            "Spanish strong preterites. Verify the irregular stem and the ending for the actual person and number. "
            "Distinguish spoken stress from a written accent. In these strong paradigms the first- and third-person "
            "singular stress falls on the stem, while forms such as pudieron have stress within the ending "
            "(pu-DIE-ron). Use the usual spelling rules for each completed form. An ending without a tilde "
            "can contain the stressed syllable.",
        ),
        _method(
            "s-11-2", r"soler|solí|solía|solían",
            "Spanish habitual soler. Use solía + infinitive for a recurring past habit described as background, "
            "preserving the action, timeframe and frequency. The RAE–ASALE dictionary lists solí as the first-person singular "
            "simple preterite. It is uncommon and does not naturally convey this imperfective framing. Give the "
            "contextual reason rather than treating that form as invalid Spanish.",
        ),
        _method(
            "s-23-1", r"por (?:o|y) para|por para|por vs para|por (?:correo|teléfono|mensajería)|"
            r"por medio|para (?:el |la )?destinatari[oa]|recipient and medium",
            "Spanish por and para. Decide the role of each phrase before supplying the preposition. For a channel "
            "or means, such as mail or telephone, use por. For the intended recipient of an object use para. "
            "Keep the original sender, recipient and active clause as given. Complete the learner's sentence "
            "and explain the two phrases. When asked for one example just for the means, give a single example "
            "of a means and end the reply there. Any other use of either preposition is outside that example.",
            section_signal=r"\b(?:complet\w*|preposici[oó]n\w*)\b",
        ),
        _method(
            "s-24-3", r"(?:no implica|no demuestra).{0,44}(?:toda|todo|otras|otros)|extrapola\w*|"
            r"generalizar.{0,40}(?:grupo|muestra)",
            "Spanish evidence-limited wording. Keep the observed group, quantities and relationship. The data "
            "describe that group and leave what happened elsewhere open. A follow-up question can ask what "
            "data from other groups would let us compare. Do not frame the question as though the available "
            "data already showed the absence of a change elsewhere.",
        ),
        _method(
            "s-28-3", r"estilo indirecto|discurso indirecto|reported speech|deixis|referencias temporales y espaciales",
            "Spanish reported speech. Track the original speaker, time and place separately from the later "
            "reporter's. Interpret mañana and aquí at the original speech event, then express the same day and "
            "place from the reporter's point of view, using explicit names if needed. A motion destination "
            "remains a destination (a + place or allí), while location uses en and origin uses desde. Adjust "
            "traer or llevar when the narrator's viewpoint changes. Retain the reporting verb's original force, "
            "the people and the objects. A future intention reported later is still what the original speaker "
            "said, without a claim that the action happened. If explaining allí, state whose current location makes it distant.",
        ),
        _method(
            "s-29-3", r"verbos de cambio|(?:ponerse|se puso).{0,70}(?:volverse|se volvió)|"
            r"(?:volverse|se volvió).{0,70}(?:ponerse|se puso)",
            "Spanish change of state. Compare what each verb conveys in the learner's two examples before swapping "
            "them. Ponerse often presents a situational state and volverse often presents a changed disposition. "
            "Use the context to explain the resulting nuance about duration and avoid absolute time rules. "
            "Check grammatical agreement in the explanation too, including the masculine noun nerviosismo.",
        ),
    ),
    "german-c1": (
        _method(
            "s-1-2 s-6-3 DEC0.2", r"konjunktiv i(?!i)|indirect speech|indirekte rede|reported speech|"
            r"attributed assertion|hedged inference|quellenreferenz",
            "German C1 source reporting. An attributed assertion names the source and what it says, for example "
            "with laut or dem Bericht zufolge. Konjunktiv I conventionally marks indirect speech, for example sei "
            "for reported ist. If its form coincides with the indicative, check whether a distinct Konjunktiv II "
            "form suits the register and meaning. Mark your own inference separately with modal or qualified "
            "language such as könnte or deutet darauf hin. Preserve the source's original scope and degree "
            "of certainty and check whether your inference needs further evidence.",
        ),
        _method(
            "s-3-3", r"nur (?:dann )?wenn|notwendige bedingung|hinreichende bedingung|(?:darf|dürfen).{0,45}nur.{0,18}wenn|"
            r"(?:necessary condition|only if).{0,45}(?:permission|permit|may)",
            "German C1 necessary conditions. In A darf nur dann geschehen, wenn B, B is required for A to be "
            "permitted. Without B the action is forbidden. When B holds, this prerequisite is met, and the rule "
            "leaves any other prerequisites and the final permission open. It does not impose an obligation. "
            "Use a paraphrase that preserves the one-way restriction, such as putting Nur wenn B first or "
            "stating the prohibition without B. Check what follows in both the B and non-B cases.",
        ),
        _method(
            "s-1-3 s-6-1", r"bildbeschreibung|grafik.{0,120}(?:veränderung|deutung)|ironie|"
            r"rezension.{0,160}(?:sachlich|umschreib\w*)|(?:neutral|objective) review paraphrase",
            "German C1 evidence and perspective. Preserve exactly which periods or groups a source compares. "
            "Two observed years need not be consecutive, and a change alone does not establish a trend or its cause. "
            "In an ironic quotation, separate literal phrasing from the possible implied evaluation. Attribute "
            "that evaluation to the reviewer in a neutral rewrite and keep uncertainty where context matters. "
            "An ironic duration or description is not independent evidence about the film.",
        ),
    ),
    "communication-business": (
        _method(
            "s-1-1 CB0.1", r"status updates?|decision requests?|decision deadlines?|escalations?|"
            r"delivery may slip|supplier is late|brief note.{0,30}?product owner",
            "Status update, decision request and escalation. Choose by what the audience must do. A status "
            "update states current facts, uncertainty, impact and next checkpoint. A decision request gives a "
            "decision owner, the choice and options, the consequence of waiting, and a confirmed decision "
            "deadline or a date to verify. Work backward from a confirmed dependency date using the action "
            "lead time. Escalate when resolution exceeds local authority or a material risk needs another "
            "owner. State the help or decision needed and which assumptions affect timing. For a short rewrite, "
            "lead with the concrete impact and its stated limits. Replace broad incident wording with those facts. "
            "Give the exact approval request once, with its proposed date. Return only the short note.",
        ),
        _method(
            "", r"acceptance criteria|empty (?:search|query)",
            "Acceptance criteria. Specify the trigger, observable result and any stated test conditions. "
            "When the request says an empty search should prompt the user, use a blank input field as that "
            "trigger and state the interpretation if needed. A valid query that finds zero matches is a "
            "different case. Add it only if requested. Flag unconfirmed performance thresholds for the "
            "stated decision owner.",
        ),
    ),
    "interdisciplinary-knowledge": (
        _method(
            "s-1-1 IK0.1 IK0.2", r"(?:descriptive|predictive|causal) claims?|confounding|selection bias|"
            r"reported (?:lower|higher)|volunteered online|external validity",
            "Match the evidence to the claim. A descriptive claim needs measurements and a defined population "
            "and sampling coverage. A predictive claim needs evaluation on held-out data that resemble future "
            "use. A causal claim needs randomized assignment or another identification design with defensible "
            "assumptions about confounding and timing. A self-selected survey can describe its respondents, "
            "with care about self-report, and gives less basis to generalize to a broader population. "
            "Name the directional claim and population before deciding what evidence is missing.",
        ),
    ),
    "research-methods": (
        _method(
            "RM0.1 RM0.2 s-1-1",
            r"research questions?|operationali[sz]\w*|variables?|hypothes[ei]s|construct validity",
            "Research questions and operationalization. Turn a broad topic into a specific, answerable question naming "
            "the target population, the independent/predictor variable (how it is manipulated or categorized), and the "
            "dependent/outcome variable (how it is measured in concrete units). Distinguish conceptual constructs from "
            "operational definitions, and state testable null and alternative hypotheses before choosing an analysis.",
        ),
        _method(
            "RM0.3 s-2-1 s-2-2",
            r"experimental|quasi[- ]experimental|random assignment|control group|confound\w*|"
            r"internal validity|external validity|correlation\w*\b.*\bcaus|selection bias",
            "Study design and causal validity. Separate correlation from causal claims: random assignment to treatment "
            "and control groups supports internal validity by balancing known and unknown confounders, whereas "
            "observational or quasi-experimental designs remain vulnerable to confounding, reverse causality, and "
            "selection bias. Check internal validity (can the effect be attributed to the treatment?) separately from "
            "external validity (does it generalize beyond the sampled setting?).",
        ),
        _method(
            "RM0.4 s-3-1",
            r"sampl(?:e|ing)|reliability|measurement validity|triangulation|replication|ethics|irb",
            "Sampling, measurement quality, and ethics. Distinguish reliability (consistency/repeatability across "
            "raters or trials) from validity (measuring the intended construct). Check whether the sampling frame "
            "matches the target population, flag convenience or self-selection bias, and note ethical safeguards "
            "(informed consent, privacy, minimal risk) and preregistration/replication limits.",
        ),
    ),
}

_WORDS = re.compile(r"[^\W_]+")
_A_STAR = re.compile(r"\ba\*")
_EVENT_CONDITIONAL = re.compile(r"\bp\s*\([^()|\n]+\|[^()|\n]+\)")
_NUMBERED_SECTION = re.compile(r"(?:section-)?([0-9]+)\.([0-9]+)")
_BINOMIAL_MOMENTS = re.compile(r"\b(?:mean|μ)\b.*\b(?:variance|v)\b|\b(?:variance|v)\b.*\b(?:mean|μ)\b")
_SECTION_METHOD_REQUEST = re.compile(
    r"^(?:what (?:do|should) i do next|which one fits here|where does it go)$|"
    r"\b(?:which|what) (?:formulas?|methods?|rules?|approach|test) "
    r"(?:do|should|can) i (?:use|choose|apply)(?: here)?$|"
    r"\b(?:guide|reference|map|overview|table) (?:of |for )?(?:the )?(?:formulas?|methods?|rules?)"
    r"(?: and when to use them)?$|"
    r"\b(?:formula|method|decision|choice) (?:guide|reference|map|overview|table)(?: here)?$|"
    r"\b(?:formulas?|methods?|rules?)\b.*\b(?:this|the current) (?:section|lesson|topic)\b|"
    r"\b(?:this|the current) (?:section|lesson|topic)\b.*\b(?:formulas?|methods?|rules?)\b",
)


def method_reference(course_id: str, message: str, section_id: str = "") -> str:
    """Return bounded course guidance for explicit topics or the verified section."""
    methods = _METHODS.get(course_id, ())
    if not methods:
        return ""
    message = message.casefold()
    if course_id == "statistics":
        message = _EVENT_CONDITIONAL.sub("conditional probability", message)
    wording = " ".join(_WORDS.findall(_A_STAR.sub("a star", message)))
    if not wording:
        return ""
    if numbered := _NUMBERED_SECTION.fullmatch(section_id or ""):
        section_id = f"s-{numbered[1]}-{numbered[2]}"
    matches = sorted(
        (match.start(), -match.end(), index)
        for index, method in enumerate(methods)
        for match in method.signal.finditer(wording)
    )
    match_lengths = {}
    furthest_end = -1
    for start, negative_end, index in matches:
        end = -negative_end
        # A longer phrase owns its span, such as "negative binomial"
        # containing "binomial". A separate mention can still select both.
        if end > furthest_end:
            match_lengths[index] = max(match_lengths.get(index, 0), end - start)
            furthest_end = end
    if match_lengths:
        ranked = sorted(match_lengths, key=lambda index: (
            -match_lengths[index], section_id not in methods[index].sections, index,
        ))
        return "\n".join(methods[index].guidance for index in ranked[:2])
    binomial_moments = course_id == "statistics" and section_id == "s-2-3" and _BINOMIAL_MOMENTS.search(wording)
    section_request = binomial_moments or _SECTION_METHOD_REQUEST.search(wording)
    return next((method.guidance for method in methods if section_id in method.sections and (
        section_request or (method.section_signal and method.section_signal.search(wording))
    )), "")
